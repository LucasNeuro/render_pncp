#!/bin/bash

# Inicia Xvfb para display virtual
Xvfb :99 -screen 0 1024x768x24 &

# Define variáveis de ambiente
export DISPLAY=:99

# Inicia a aplicação
uvicorn main:app --host 0.0.0.0 --port $PORT
