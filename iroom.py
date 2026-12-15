#!/usr/bin/python
# -*- coding: utf-8 -*-

import os
import json
import time
from flask import Flask, render_template, request, redirect, url_for, session, Response, jsonify
from flaskext.mysql import MySQL

app = Flask(__name__)

# Carga configuracion desde variable de entorno IROOM_SETTINGS
app.config.from_envvar('IROOM_SETTINGS', silent=True)
if not app.config.get('SECRET_KEY'):
    app.config['SECRET_KEY'] = 'admin'

mysql = MySQL()
mysql.init_app(app)

SENSORS_MAP = [
    ('temperature', 'temperatura', 0),
    ('humidity', 'humedad', 1),
    ('light', 'luz', 2),
    ('sound', 'sonido', 3),
    ('motion', 'movimiento', 4),
]

last_value = [None, None, None, None, None]


def event_sensor():
    while True:
        conn = mysql.connect()
        cursor = conn.cursor()
        for db_name, sse_tipo, idx in SENSORS_MAP:
            cursor.execute(
                "SELECT valor FROM sensors WHERE nombre=%s ORDER BY time DESC LIMIT 1",
                (db_name,)
            )
            row = cursor.fetchone()
            if row is not None:
                valor = int(row[0])
                if valor != last_value[idx]:
                    sensor = {"tipo": sse_tipo, "valor": valor}
                    data_json = json.dumps(sensor)
                    print(sensor)
                    yield 'data: %s\n\n' % str(data_json)
                    last_value[idx] = valor
        cursor.close()
        conn.close()
        time.sleep(1)


@app.route('/')
def main():
    return render_template('index.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    error = None
    valid_user = app.config.get('USERNAME', 'administrador')
    valid_pass = app.config.get('PASSWORD', 'admin')
    if request.method == 'POST':
        username = request.form.get('username', '')
        password = request.form.get('password', '')
        if username != valid_user or password != valid_pass:
            error = 'Credenciales incorrectas'
        else:
            session['logged_in'] = True
            session['username'] = username
            return redirect(url_for('sensors'))
    return render_template('login.html', error=error)


@app.route('/logout')
def logout():
    session.pop('logged_in', None)
    session.pop('username', None)
    return redirect(url_for('main'))


@app.route('/sensors')
def sensors():
    if not session.get('logged_in'):
        return redirect(url_for('login'))
    return render_template('sensors.html')


@app.route('/update_sensor')
def sse_request():
    return Response(event_sensor(), mimetype='text/event-stream')


@app.route('/iluminacion')
def iluminacion():
    if not session.get('logged_in'):
        return redirect(url_for('login'))
    return render_template('iluminacion.html')


@app.route('/setcolor', methods=['GET'])
def setcolor():
    color_hex = request.args.get('color', '').lstrip('#')
    if len(color_hex) != 6:
        return jsonify({'error': 'Color invalido'}), 400
    red = int(color_hex[0:2], 16)
    green = int(color_hex[2:4], 16)
    blue = int(color_hex[4:6], 16)

    conn = mysql.connect()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO sensors(nombre, valor) VALUES (%s, %s)", ('red', red))
    cursor.execute("INSERT INTO sensors(nombre, valor) VALUES (%s, %s)", ('green', green))
    cursor.execute("INSERT INTO sensors(nombre, valor) VALUES (%s, %s)", ('blue', blue))
    conn.commit()
    cursor.close()
    conn.close()

    return jsonify({'color': '#' + color_hex, 'red': red, 'green': green, 'blue': blue})


@app.route('/URL/<codigo>')
def url_shortener(codigo):
    if not session.get('logged_in'):
        return redirect(url_for('login'))

    conn = mysql.connect()
    cursor = conn.cursor()
    cursor.execute("SELECT url FROM urls WHERE codigo=%s", (codigo,))
    row = cursor.fetchone()
    cursor.close()
    conn.close()

    if row is not None and row[0]:
        return redirect(row[0], code=307)
    return redirect(url_for('main'))


if __name__ == '__main__':
    with app.test_request_context():
        app.debug = True
        app.run(host='0.0.0.0', threaded=True)
