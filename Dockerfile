FROM python:3.12-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
COPY flower_demo/ flower_demo/
USER 10001:10001
EXPOSE 8000
CMD ["python", "-m", "flower_demo.serve", "--host", "0.0.0.0"]
