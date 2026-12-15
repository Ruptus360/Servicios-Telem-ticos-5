#!/usr/bin/python
# -*- coding: utf-8 -*-

import os
import time
import json
import urllib3
import mysql.connector

db = mysql.connector.connect(host="localhost", user="adroom", passwd="adminroom", db="iroom")
cursor = db.cursor()

type_sensor = ['temperature', 'humidity', 'light', 'sound', 'motion']
last_value = [0, 0, 0, 0, 0, 0, 0, 0]

# IP de la máquina virtual / host donde corre el emulador IROOM
server = 'http://127.0.0.1:8000/'
http = urllib3.PoolManager()


def updateSensor(code):
    value = 0
    try:
        response = http.request('GET', server + type_sensor[code])
        data = json.loads(response.data.decode('utf-8'))
        value = int(data[type_sensor[code]])
        print(f"{type_sensor[code]}: {value}")
    except Exception:
        print('Error de leer dato de sensor')
        return

    if value != last_value[code]:
        try:
            cursor.execute(
                "INSERT INTO sensors(nombre, valor) VALUES (%s, %s)",
                (type_sensor[code], value)
            )
            db.commit()
            last_value[code] = value
        except Exception:
            print('Error al insertar en base de datos')


def controlLightColor():
    try:
        cursor.execute("SELECT valor FROM sensors WHERE nombre='red' ORDER BY time DESC LIMIT 1")
        row_r = cursor.fetchone()
        if row_r is not None:
            red = int(row_r[0])
            if red != last_value[5]:
                last_value[5] = red
                print("red:" + str(red))
                http.request('PUT', server + 'red/' + str(red))

        cursor.execute("SELECT valor FROM sensors WHERE nombre='green' ORDER BY time DESC LIMIT 1")
        row_g = cursor.fetchone()
        if row_g is not None:
            green = int(row_g[0])
            if green != last_value[6]:
                last_value[6] = green
                print("green:" + str(green))
                http.request('PUT', server + 'green/' + str(green))

        cursor.execute("SELECT valor FROM sensors WHERE nombre='blue' ORDER BY time DESC LIMIT 1")
        row_b = cursor.fetchone()
        if row_b is not None:
            blue = int(row_b[0])
            if blue != last_value[7]:
                last_value[7] = blue
                print("blue:" + str(blue))
                http.request('PUT', server + 'blue/' + str(blue))
    except Exception:
        print('Error al consultar de base de datos o conectar con iroom')


if __name__ == "__main__":
    cursor = db.cursor(buffered=True)
    cursor.execute("DROP TABLE IF EXISTS sensors")
    cursor.execute(
        "CREATE TABLE sensors(time TIMESTAMP DEFAULT CURRENT_TIMESTAMP, nombre VARCHAR(15), valor INTEGER)"
    )
    cursor.execute("INSERT INTO sensors(nombre, valor) VALUES(%s, %s)", ('temperature', 20))
    cursor.execute("INSERT INTO sensors(nombre, valor) VALUES(%s, %s)", ('humidity', 40))
    cursor.execute("INSERT INTO sensors(nombre, valor) VALUES(%s, %s)", ('light', 30))
    cursor.execute("INSERT INTO sensors(nombre, valor) VALUES(%s, %s)", ('sound', 10))
    cursor.execute("INSERT INTO sensors(nombre, valor) VALUES(%s, %s)", ('motion', 0))
    cursor.execute("INSERT INTO sensors(nombre, valor) VALUES(%s, %s)", ('red', 20))
    cursor.execute("INSERT INTO sensors(nombre, valor) VALUES(%s, %s)", ('blue', 20))
    cursor.execute("INSERT INTO sensors(nombre, valor) VALUES(%s, %s)", ('green', 20))
    db.commit()
    print('Base de datos creada, comienza la consulta de sensores')

    while True:
        for code in range(0, 5):
            updateSensor(code)
            time.sleep(1)
        controlLightColor()
