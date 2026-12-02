FROM php:8.3-cli

RUN apt-get update && apt-get install -y \
    git \
    unzip \
    libzip-dev \
    libssl-dev \
    libcurl4-openssl-dev \
    pkg-config \
    && rm -rf /var/lib/apt/lists/*

RUN curl -fsSL --retry 3 https://pecl.php.net/get/mongodb-1.21.2.tgz -o /tmp/mongodb.tgz \
    && pecl install /tmp/mongodb.tgz \
    && rm -f /tmp/mongodb.tgz \
    && docker-php-ext-enable mongodb

RUN docker-php-ext-install zip bcmath sockets

COPY --from=composer:2 /usr/bin/composer /usr/bin/composer

WORKDIR /var/www/html
EXPOSE 8001

CMD ["php", "artisan", "serve", "--host=0.0.0.0", "--port=8001"]
