# Buscador Facial

**Aplicação local de busca e comparação facial em coleções de imagens.**

O Buscador Facial permite localizar fotografias que podem conter uma pessoa visualmente semelhante à imagem de referência, analisando arquivos armazenados em pastas locais ou em pastas públicas do Google Drive.

A aplicação utiliza **OpenCV, YuNet e SFace** para detecção e comparação facial. O processamento é realizado localmente no computador, sem depender de um serviço remoto de reconhecimento facial.

> **Importante:** o sistema não confirma identidades nem deve ser utilizado como ferramenta definitiva de identificação de pessoas. Os resultados representam correspondências estimadas por similaridade facial e exigem revisão humana.

## Visão geral

O projeto foi desenvolvido para facilitar a busca de rostos em grandes coleções de fotografias, oferecendo uma interface gráfica para selecionar uma imagem de referência, configurar a busca e visualizar os resultados encontrados.

A aplicação combina um frontend em React com uma API local em Python/FastAPI, integrando modelos de visão computacional para realizar a análise das imagens.

## Funcionalidades

- **Imagem de referência:** seleção de uma fotografia para iniciar a comparação facial.
- **Busca local:** análise de imagens armazenadas em pastas do computador.
- **Integração com Google Drive:** busca em pastas públicas compartilhadas por link, com permissão de leitor.
- **Detecção facial:** utilização do modelo YuNet para localizar rostos nas imagens.
- **Comparação facial:** utilização do modelo SFace para calcular similaridade entre rostos.
- **Configuração de similaridade:** ajuste do limiar utilizado para selecionar possíveis correspondências.
- **Visualização de candidatos:** apresentação dos resultados encontrados para análise.
- **Acompanhamento da busca:** exibição do progresso, da quantidade de resultados e dos arquivos que apresentaram falhas.
- **Controle da execução:** possibilidade de interromper uma busca.
- **Cópia de resultados:** seleção e cópia dos resultados para uma pasta local.
- **Integridade dos modelos:** download dos modelos ONNX com validação SHA-256 no primeiro uso.

## Interface

## Interface

### Tela principal

![Tela principal do Buscador Facial](docs/prints/tela-principal.png)

### Configuração da busca

![Configuração da busca](docs/prints/configuracao-busca.png)

### Resultados da análise

![Resultados da análise](docs/prints/resultados.png)

## Tecnologias utilizadas

| Tecnologia   | Aplicação no projeto                             |
| ------------ | ------------------------------------------------ |
| Python 3.12  | Backend e processamento                          |
| FastAPI      | API local                                        |
| Uvicorn      | Servidor da aplicação                            |
| OpenCV       | Processamento de imagens e reconhecimento facial |
| YuNet        | Detecção de rostos                               |
| SFace        | Comparação facial                                |
| NumPy        | Operações numéricas                              |
| gdown        | Acesso aos arquivos do Google Drive              |
| React 19     | Interface de usuário                             |
| Vite         | Ambiente de desenvolvimento e build              |
| Lucide React | Ícones da interface                              |

## Arquitetura

A aplicação é dividida em duas partes principais:

**Frontend**

- Desenvolvido com React e Vite.
- Responsável pela interface, seleção das imagens, configurações e apresentação dos resultados.
- Comunica-se com o backend por meio de uma API local.

**Backend**

- Desenvolvido em Python com FastAPI.
- Responsável pela leitura das imagens, detecção facial e comparação de similaridade.
- Utiliza os modelos YuNet e SFace por meio do OpenCV.

O backend é executado localmente em `127.0.0.1:8000`, enquanto a interface de desenvolvimento fica disponível em `127.0.0.1:5173`.

## Requisitos

- Windows 10 ou Windows 11.
- Python 3.12, obrigatório para as versões fixadas das dependências.
- Python Launcher (`py`) disponível.
- Node.js e npm.
- Conexão com a internet na primeira inicialização para instalação das dependências e download dos modelos.

## Instalação e execução

### Método recomendado

1. Baixe ou clone este repositório.
2. Acesse a pasta principal `buscador`.
3. Execute o arquivo `INICIAR.bat`.
4. Na primeira execução, o instalador prepara o ambiente virtual, instala as dependências, baixa e verifica os modelos e instala as dependências do frontend.
5. O navegador será aberto em:

   `http://127.0.0.1:5173`

O backend fica disponível em `127.0.0.1:8000`.

**Não exponha a API à rede pública.**

### Inicialização manual

Caso prefira iniciar os serviços separadamente:

**Backend — PowerShell ou Prompt de Comando**

```powershell
cd backend
py -3.12 -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python baixar_modelos.py
python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

**Frontend — em outro terminal**

```powershell
cd frontend
npm ci
npm run dev
```

## Modelos de IA

Os modelos ONNX não são armazenados diretamente no repositório.

O script `backend/baixar_modelos.py` realiza o download dos modelos YuNet e SFace a partir de suas páginas de distribuição no Hugging Face e verifica o SHA-256 dos arquivos antes de aceitá-los.

Modelos utilizados:

- [OpenCV YuNet — Face Detection](https://huggingface.co/opencv/face_detection_yunet)
- [OpenCV SFace — Face Recognition](https://huggingface.co/opencv/face_recognition_sface)

## Privacidade e uso responsável

O processamento facial envolve dados biométricos, que são considerados dados pessoais sensíveis pela Lei Geral de Proteção de Dados (LGPD).

Por isso, o uso da aplicação deve observar os seguintes cuidados:

- Utilize somente imagens para as quais exista autorização e base legal adequada.
- Avalie finalidade, transparência, segurança, retenção e direitos dos titulares antes de processar imagens de outras pessoas.
- O processamento facial é realizado localmente no computador.
- Na busca pelo Google Drive, as imagens da pasta pública são baixadas temporariamente para análise. Os arquivos que não se tornam resultados ou candidatos são apagados durante o processo.
- Os resultados e arquivos temporários permanecem no computador até a limpeza, o encerramento ou a remoção/cópia pelo usuário.
- A aplicação foi desenvolvida para uso local e não oferece autenticação multiusuário, controle de acesso corporativo ou implantação em servidor.
- Resultados de similaridade podem apresentar falsos positivos e falsos negativos. Nunca devem ser utilizados como única base para decisões sobre pessoas.

## Limitações conhecidas

- Interface e scripts de inicialização voltados ao Windows.
- O acesso ao Google Drive depende de a pasta estar compartilhada como **“Qualquer pessoa com o link”**.
- O Google Drive pode impor limites de acesso e download.
- O desempenho depende da capacidade da CPU, da resolução das imagens e do tamanho da coleção analisada.
- O limiar de similaridade precisa ser avaliado para cada conjunto de imagens.
- Não existe um valor universal que garanta uma identificação correta.
- O projeto não possui backend remoto, banco de dados, autenticação ou sistema de pagamentos.

## Estrutura do projeto

```text
buscador/
├── backend/
│   ├── main.py
│   ├── reconhecimento.py
│   ├── baixar_modelos.py
│   ├── requirements.txt
│   └── models/
│       └── modelos ONNX baixados no primeiro uso
│
├── frontend/
│   ├── package.json
│   ├── package-lock.json
│   └── src/
│
├── INICIAR.bat
└── README.md
```

## Licenciamento

Este repositório ainda não declara uma licença própria para redistribuição do código.

As licenças e condições de uso dos modelos e das dependências de terceiros também devem ser respeitadas.
