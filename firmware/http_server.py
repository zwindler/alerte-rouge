import uasyncio as asyncio
import ujson as json
from microdot import Microdot, Response
import leds
from alerts import SEVERITY_PATTERNS

PORT = 80
app = Microdot()

alert_engine = None
config_module = None


@app.route('/api/alert', methods=['POST'])
async def alert_post(request):
    data = request.json or {"title": "Alert", "severity": "critical"}
    alert_engine.push(data)
    return 'OK\n'


@app.route('/api/webhook/prometheus', methods=['POST'])
async def webhook_prometheus(request):
    data = request.json or {}
    status = data.get("status", "firing")
    for prom_alert in data.get("alerts", []):
        labels = prom_alert.get("labels", {})
        alert_id = prom_alert.get("fingerprint") or labels.get("alertname")
        if status == "resolved":
            alert_engine.ack(alert_id)
            continue
        annotations = prom_alert.get("annotations", {})
        sev = labels.get("severity", "critical")
        title = annotations.get("summary", labels.get("alertname", "Prometheus Alert"))
        pattern = SEVERITY_PATTERNS.get(sev, "flash_red")
        alert_engine.push({
            "id": alert_id,
            "severity": sev,
            "title": title,
            "pattern": pattern,
            "prometheus_status": status,
        })
    return 'OK\n'


@app.route('/api/status')
async def api_status(request):
    return {
        "alert_count": alert_engine.count,
        "current": alert_engine.current(),
    }


@app.route('/api/patterns')
async def api_patterns(request):
    return leds.ALL_PATTERNS


@app.route('/api/config', methods=['GET'])
async def get_config(request):
    if not config_module:
        return Response('Config unavailable\n', status_code=503)
    cfg = config_module.load()
    return _mask_config(cfg)


@app.route('/api/config', methods=['POST'])
async def post_config(request):
    if not config_module:
        return Response('Config unavailable\n', status_code=503)
    data = request.json
    if not data:
        return Response('Bad Request\n', status_code=400)
    cfg = config_module.load()
    current_key = cfg.get("device", {}).get("config_key", "")
    if not current_key:
        return Response('Config disabled\n', status_code=403)
    key = data.pop("config_key", None)
    if key != current_key:
        return Response('Unauthorized\n', status_code=401)
    for section, values in data.items():
        if section not in cfg or not isinstance(values, dict):
            continue
        for k, v in values.items():
            if v == "***" and k in cfg[section]:
                continue
            cfg[section][k] = v
    config_module.save(cfg)
    asyncio.create_task(_reboot())
    return 'Reboot...\n'


async def _reboot():
    await asyncio.sleep(1)
    import machine
    machine.reset()


@app.route('/')
async def index(request):
    if not config_module:
        return Response('<h1>Config unavailable</h1>', status_code=503)
    cfg = config_module.load()
    if not cfg.get("device", {}).get("config_key", ""):
        return Response(
            '<html><body style="font-family:sans-serif;background:#1a1a2e;color:#eee;padding:12px">'
            '<h1>Configuration disabled</h1>'
            '<p>Configuration is disabled. Set a <code>config_key</code> in the device settings '
            'via REPL or <code>/api/config</code> POST to enable it.</p>'
            '</body></html>',
            headers={'Content-Type': 'text/html'})
    return Response(body=_config_html(), headers={'Content-Type': 'text/html'})


SENSITIVE = ("password", "config_key")


def _mask_config(cfg):
    masked = {}
    for section, values in cfg.items():
        if isinstance(values, dict):
            masked[section] = {}
            for k, v in values.items():
                if k in SENSITIVE and v:
                    masked[section][k] = "***"
                else:
                    masked[section][k] = v
        else:
            masked[section] = values
    return masked


async def start(engine, config_module=None, on_status=None):
    global alert_engine
    alert_engine = engine
    globals()['config_module'] = config_module

    async def serve(reader, writer):
        if not hasattr(writer, 'awrite'):
            async def _awrite(data):
                if not data:
                    return
                off = 0
                while off < len(data):
                    n = writer.s.write(data[off:])
                    if n is None:
                        await asyncio.sleep_ms(50)
                    else:
                        off += n
                        await asyncio.sleep_ms(5)
            async def _aclose():
                try:
                    writer.close()
                    await writer.wait_closed()
                except:
                    pass
            writer.awrite = _awrite
            writer.aclose = _aclose
        await app.handle_request(reader, writer)

    server = await asyncio.start_server(serve, "0.0.0.0", PORT)
    if on_status:
        on_status("http_ready")
    await server.wait_closed()


def _config_html():
    return ('<style>' 
    'body{font-family:sans-serif;background:#1a1a2e;color:#eee;padding:12px;max-width:600px;margin:0 auto}'
    'h2{background:#e94560;color:#0f3460;padding:3px 6px;margin:14px 0 6px;font-size:.9em;border-radius:2px}'
    'label{display:block;margin:4px 0;font-size:.85em}'
    'input{width:200px;padding:3px 5px;border:1px solid #555;border-radius:2px;background:#16213e;color:#eee;margin-left:6px}'
    'input[type=checkbox]{width:auto}'
    'button{background:#e94560;color:#fff;border:none;padding:6px 16px;margin-top:10px;width:100%;border-radius:2px}'
    '#m{padding:6px;margin:6px 0;color:#0f0}'
    '</style>'
    '<div style="margin-bottom:10px">'
    '<label>Config Key <input id="ck" type="password" placeholder="enter password to save"></label></div>'
    '<div id=m></div><div id=a></div><button id=b onclick=sv()>Save</button>'
    '<script>'
    'let D=[];'
    'async function ld(){let c=await(await fetch("/api/config")).json();let h="";'
    'for(let s in c){h+="<h2>"+s+"</h2>";for(let k in c[s]){if(k=="config_key")continue;let v=c[s][k],t=typeof v;'
    'D.push([s,k,t]);let tp=t=="boolean"?"checkbox":t=="number"?"number":k.includes("pass")?"password":"text";'
    'let sp=tp=="number"&&!Number.isInteger(v)?" step=0.1":"";'
    'h+="<label>"+k+" <input id="+s+"_"+k+" type="+tp+sp+(tp!="checkbox"?" value="+(v??""):"")+(tp=="checkbox"&&v?" checked":"")+"></label>"}}'
    'document.getElementById("a").innerHTML=h}'
    'async function sv(){let b=document.getElementById("b");b.disabled=1;let o={};'
    'let ck=document.getElementById("ck");if(ck&&ck.value)o.config_key=ck.value;'
    'for(let d of D){let e=document.getElementById(d[0]+"_"+d[1]);if(!e)continue;'
    'if(!o[d[0]])o[d[0]]={};'
    'if(d[2]=="boolean")o[d[0]][d[1]]=e.checked;'
    'else if(d[2]=="number")o[d[0]][d[1]]=parseFloat(e.value);'
    'else o[d[0]][d[1]]=e.value}'
    'try{let r=await fetch("/api/config",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(o)});'
    'if(r.ok)document.getElementById("m").textContent="Saved! Rebooting...";else throw Error(r.status)}'
    'catch(e){document.getElementById("m").textContent=e.message}finally{b.disabled=0}}'
    'ld();</script>')
