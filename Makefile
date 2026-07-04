PORT ?= /dev/ttyUSB0
BAUD ?= 115200
FIRMWARE ?= ESP32_GENERIC-*.bin
PYTHON ?= python3
FILES = firmware/main.py firmware/config.py firmware/wifi.py firmware/alerts.py firmware/leds.py firmware/button.py firmware/http_server.py firmware/microdot.py firmware/boot.py firmware/webrepl_cfg.py
DEPLOY_DIR = firmware/

# Usage:
#   make deploy          # sg dialout -c "make deploy" si dialout pas persistant
#   sudo make flash      # flash firmware (sudo nécessaire pour esptool)
#   sudo -E make deploy  # déploiement avec sudo (préserve le PATH)

.PHONY: flash deploy repl monitor clean lint reset redeploy install-deps

install-deps:
	$(PYTHON) -m pip install esptool mpremote

flash:
	$(PYTHON) -m esptool --port $(PORT) erase_flash
	$(PYTHON) -m esptool --port $(PORT) --baud 921600 write_flash -z 0x1000 $(FIRMWARE)

deploy:
	for f in $(FILES); do $(PYTHON) -m mpremote connect $(PORT) cp $$f :$$(basename $$f); done

repl:
	$(PYTHON) -m mpremote connect $(PORT)

monitor:
	$(PYTHON) -m mpremote connect $(PORT)

reset:
	$(PYTHON) -m mpremote connect $(PORT) reset

redeploy: deploy reset

clean:
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null; true
	find . -type f -name '*.pyc' -delete

webrepl:
	$(PYTHON) -m mpremote connect $(PORT) exec "import webrepl_setup"
