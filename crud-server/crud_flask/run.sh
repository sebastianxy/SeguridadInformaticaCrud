#!/bin/bash
cd /home/vagrant/crud_flask
source venv/bin/activate
export SECRET_KEY="clave-segura-para-mi-crud"
python app.py
