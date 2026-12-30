FROM python:3.14
WORKDIR /app
COPY . .
RUN pip install --no-cache-dir -r requirements.txt
COPY start.sh /app/start.sh
RUN chmod +x /app/start.sh
CMD ["/app/start.sh"]