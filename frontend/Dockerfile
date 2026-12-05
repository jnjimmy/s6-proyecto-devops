# Imagen del servicio frontend (sitio estático servido por Nginx)
FROM nginx:alpine

# Archivos de la interfaz web
COPY src/ /usr/share/nginx/html/

# La configuración del proxy hacia la API (config/nginx.conf) se monta
# desde compose.yaml como volumen de solo lectura.

EXPOSE 80
