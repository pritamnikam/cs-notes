FROM python:3.12-slim
RUN pip install --no-cache-dir jupyterlab nbformat kafka-python-ng "psycopg[binary]"
WORKDIR /work
EXPOSE 8888
CMD ["jupyter","lab","--ip=0.0.0.0","--no-browser","--allow-root","--ServerApp.token=masterclass","--notebook-dir=/work"]
