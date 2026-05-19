import os
import sys
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service

# Point to dummy driver path
opts = Options()
opts.debugger_address = 'host.docker.internal:9223'
# Fake binary location to trick Selenium Manager so it doesn't download Chrome
opts.binary_location = '/bin/true'
service = Service('/bin/false')

try:
    webdriver.Chrome(options=opts, service=service)
except Exception as e:
    print('ERROR:', type(e).__name__, '-', e)
