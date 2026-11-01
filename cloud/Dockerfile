FROM python:3.12-slim
WORKDIR /app
COPY tmbot ./tmbot
COPY rules ./rules
COPY data ./data
COPY cloud/webui.py ./cloud/webui.py
ENV TMBOT_HOME=/data TMBOT_PORT=8080 PYTHONUNBUFFERED=1
VOLUME /data
EXPOSE 8080
CMD ["python3", "cloud/webui.py"]
