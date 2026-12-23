# Changelog

## 0.1.1 — preparação para publicação

- Restringida a origem CORS ao frontend local.
- Endpoint de imagem limitado aos arquivos registrados nos resultados da busca atual.
- Validação mais rigorosa dos links de pastas do Google Drive.
- Adicionadas validações de entrada para as requisições da API.
- Criado `.gitignore` para ambientes virtuais, dependências, caches e modelos baixados.
- Modelos ONNX removidos do pacote e mantidos no instalador com verificação SHA-256.
- README refeito com instalação, limitações e orientações de privacidade/uso responsável.
- Inicializador do frontend alterado para `npm ci`, usando o lockfile.
