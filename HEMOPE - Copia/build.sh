#!/bin/bash

# Nome da imagem e container
IMAGE_NAME=doacao-api-image
CONTAINER_NAME=doacao-api

# Build da imagem
echo "🔨 Construindo imagem..."
docker build -t $IMAGE_NAME -f Dockerfile .

# Exportar como .tar
echo "📦 Exportando imagem como tar..."
docker save -o doacao-api.tar $IMAGE_NAME

echo "✅ Imagem salva como doacao-api.tar"

