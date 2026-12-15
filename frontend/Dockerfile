FROM nginx:alpine
# 拷贝网页
COPY index.html /usr/share/nginx/html/
# 覆盖默认配置
COPY nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 80