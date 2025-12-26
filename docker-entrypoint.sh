#!/bin/bash
# Entrypoint script to start both cron and gunicorn

# Start cron service in the background
service cron start

# Start gunicorn in the foreground
exec gunicorn mablex.wsgi:application --bind 0.0.0.0:$PORT --workers 2 --threads 4
