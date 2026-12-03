FROM python:3.14-slim
WORKDIR /app
COPY server.py wellness.py demo_data.py companion.py auth.py study.py wsgi.py schema.sql ./
COPY static ./static
ENV HOST=0.0.0.0 PORT=8000 GYM_DB=/data/gym.sqlite3
RUN mkdir /data && chown 10001:10001 /data /app
USER 10001:10001
VOLUME ["/data"]
EXPOSE 8000
CMD ["python3", "server.py"]
