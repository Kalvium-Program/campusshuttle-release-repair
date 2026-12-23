FROM python:3.12-slim-bookworm
ARG APP_VERSION
ENV APP_VERSION=${APP_VERSION}
COPY server.py /app/server.py
USER 10001:10001
EXPOSE 8080
CMD ["python3", "-u", "/app/server.py"]
