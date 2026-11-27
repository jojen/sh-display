"""Hardware interface for the Waveshare e-Paper HAT on a Raspberry Pi.

Drop-in replacement for Waveshare's epdconfig.py that uses RPi.GPIO and
spidev (both preinstalled on Raspbian) instead of gpiozero. Only the
functions used by epd7in5_V2.py are implemented.
"""
import time

import RPi.GPIO as GPIO
import spidev

RST_PIN = 17
DC_PIN = 25
CS_PIN = 8
BUSY_PIN = 24
PWR_PIN = 18

SPI = spidev.SpiDev()


def digital_write(pin, value):
    # CS is driven by the SPI hardware (spidev0.0), so it is not touched here.
    if pin != CS_PIN:
        GPIO.output(pin, value)


def digital_read(pin):
    return GPIO.input(pin)


def delay_ms(delaytime):
    time.sleep(delaytime / 1000.0)


def spi_writebyte(data):
    SPI.writebytes(data)


def spi_writebyte2(data):
    SPI.writebytes2(data)


def module_init():
    GPIO.setmode(GPIO.BCM)
    GPIO.setwarnings(False)
    GPIO.setup(RST_PIN, GPIO.OUT)
    GPIO.setup(DC_PIN, GPIO.OUT)
    GPIO.setup(PWR_PIN, GPIO.OUT)
    GPIO.setup(BUSY_PIN, GPIO.IN)
    GPIO.output(PWR_PIN, 1)
    SPI.open(0, 0)
    SPI.max_speed_hz = 4000000
    SPI.mode = 0b00
    return 0


def module_exit():
    SPI.close()
    GPIO.output(RST_PIN, 0)
    GPIO.output(DC_PIN, 0)
    GPIO.output(PWR_PIN, 0)
    GPIO.cleanup([RST_PIN, DC_PIN, PWR_PIN, BUSY_PIN])
