# Use an official lightweight Python image
FROM python:3.14-slim

# Set the working directory
WORKDIR /app

# Copy project files into the container
COPY . /app

# Install dependencies
RUN pip install -r requirements.txt

# Expose port 8000 for Flask
EXPOSE 8000

# Launch logbook webserver
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "logbook:app"]
