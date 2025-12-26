#!/bin/bash
# Cron job to run product monitoring every 2 hours

# Set the Django environment
export DJANGO_SETTINGS_MODULE=mablex.settings
export PYTHONPATH=/app:$PYTHONPATH

# Change to the app directory
cd /app

# Run the monitoring
echo "[$(date)] Running product monitoring..."
python manage.py run_monitor --force

# Log the result
echo "[$(date)] Monitoring run completed" >> /var/log/monitoring.log
