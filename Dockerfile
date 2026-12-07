# Container of the web application (for Cloud Run)
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY app.py .
COPY .streamlit .streamlit
CMD streamlit run app.py --server.port $PORT --server.address 0.0.0.0
