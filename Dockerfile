FROM node:22-slim
RUN apt-get update && apt-get install -y --no-install-recommends python3 ca-certificates && rm -rf /var/lib/apt/lists/* \
 && npm install -g @anthropic-ai/claude-code && npm cache clean --force
USER node
ENV HOME=/home/node DISABLE_AUTOUPDATER=1 DISABLE_TELEMETRY=1
WORKDIR /home/node/app
COPY --chown=node worker.py .
EXPOSE 7860
CMD ["python3", "-u", "worker.py"]
