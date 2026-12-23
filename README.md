# Busca de Fotos por Rosto

Aplicação desktop-local para localizar, em uma pasta do computador ou em uma pasta pública do Google Drive, fotos que podem conter a mesma pessoa da imagem de referência.

O processamento de detecção e comparação facial é executado localmente com OpenCV, YuNet e SFace. A aplicação não é um serviço de identificação de pessoas e não confirma identidade: os resultados são correspondências estimadas por similaridade e precisam de revisão humana.

## Funcionalidades

- Seleção de uma foto de referência.
- Busca em pastas locais, preservando a estrutura de subpastas.
- Busca em pastas públicas do Google Drive (permissão de leitor suficiente).
- Detecção facial com YuNet e comparação com SFace.
- Ajuste do limiar de similaridade e exibição de candidatos.
- Progresso, contagem de resultados e registro de arquivos que falharam.
- Interrupção da busca e cópia dos resultados selecionados para uma pasta local.
- Download dos modelos ONNX com validação SHA-256 no primeiro uso.

## Requisitos

- Windows 10 ou 11 (os arquivos de inicialização `.bat` foram preparados para Windows).
- Python 3.12 (obrigatório para as versões fixadas das dependências), com o Python Launcher `py` disponível.
- Node.js e npm.
- Conexão com a internet na primeira inicialização para instalar dependências e baixar os modelos.

## Como iniciar

1. Baixe ou clone este repositório.
2. Entre na pasta `buscador`.
3. Execute `INICIAR.bat`.
4. Na primeira execução, o instalador cria o ambiente virtual, instala as dependências, baixa e verifica os modelos e instala as dependências do frontend.
5. O navegador abrirá em `http://127.0.0.1:5173`.

O backend fica disponível apenas em `127.0.0.1:8000`. Não exponha essa API à rede pública.

## Inicialização manual

Backend (PowerShell ou Prompt de Comando):

```powershell
cd backend
py -3.12 -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python baixar_modelos.py
python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

Frontend, em outro terminal:

```powershell
cd frontend
npm ci
npm run dev
```

## Modelos de IA

Os arquivos ONNX não são versionados neste repositório. O script `backend/baixar_modelos.py` baixa os modelos YuNet e SFace das páginas oficiais de distribuição do OpenCV no Hugging Face e confere o SHA-256 antes de aceitar os arquivos.

- [OpenCV YuNet](https://huggingface.co/opencv/face_detection_yunet)
- [OpenCV SFace](https://huggingface.co/opencv/face_recognition_sface)

## Privacidade e uso responsável

- Use somente imagens que você tenha autorização e base legal para processar.
- Dados biométricos são dados pessoais sensíveis pela LGPD. O responsável pelo uso deve avaliar a base legal, finalidade, transparência, segurança, retenção e direitos dos titulares antes de processar imagens de outras pessoas.
- O processamento facial acontece no computador. Na opção Google Drive, as imagens da pasta pública são baixadas temporariamente para o computador para análise; os arquivos que não viram resultados/candidatos são apagados durante o processo.
- Os resultados da busca e os arquivos temporários permanecem no computador até a limpeza/encerramento ou até serem copiados/removidos pelo usuário.
- A aplicação foi pensada para uso local e não inclui autenticação multiusuário, controle de acesso corporativo ou implantação em servidor.
- Similaridade facial pode gerar falsos positivos e falsos negativos. Não use os resultados como única base para decisões sobre pessoas.

## Limitações conhecidas

- A interface e os scripts de inicialização são voltados ao Windows.
- O acesso ao Google Drive depende de a pasta estar compartilhada como “Qualquer pessoa com o link” e pode estar sujeito a limites do Google.
- O desempenho depende da CPU, da resolução das imagens e do tamanho da coleção.
- O limiar de similaridade precisa ser avaliado para cada conjunto de imagens; não existe um valor universal que garanta identificação correta.
- Não há backend remoto, banco de dados, autenticação ou pagamentos.

## Estrutura

```text
buscador/
├── backend/
│   ├── main.py
│   ├── reconhecimento.py
│   ├── baixar_modelos.py
│   ├── requirements.txt
│   └── models/           # modelos baixados no primeiro uso
├── frontend/
│   ├── package.json
│   ├── package-lock.json
│   └── src/
├── INICIAR.bat
└── README.md
```

## Tecnologias

- Python, FastAPI e Uvicorn
- OpenCV (YuNet e SFace), NumPy e gdown
- React 19, Vite e Lucide React

## Licenciamento

Este repositório ainda não declara uma licença para redistribuição do código. As licenças e condições dos modelos e das dependências de terceiros também devem ser respeitadas.
