# Author: Heba Abu Al-Laban (220203135) - Faculty of IT, Islamic University of Gaza
# Web front-end container for Google Cloud Run
FROM python:3.11-slim
WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app ./app
ENV MODE=cloud PORT=8080
CMD exec gunicorn -b :$PORT -w 2 --threads 4 --timeout 120 app.main:app
