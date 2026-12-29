
import React, { useEffect, useMemo, useState } from 'react';
import { createRoot } from 'react-dom/client';
import {
  Camera, FolderOpen, Search, Square, Copy, CheckCircle2,
  Image as ImageIcon, Users, Gauge, RefreshCw, AlertCircle, Cloud,
  Sun, Moon
} from 'lucide-react';
import './styles.css';

const API = 'http://127.0.0.1:8000';

function App() {
  const [reference, setReference] = useState('');
  const [folder, setFolder] = useState('');
  const [sourceType, setSourceType] = useState('local');
  const [driveUrl, setDriveUrl] = useState('');
  const [driveInfo, setDriveInfo] = useState('');
  const [threshold, setThreshold] = useState(0.40);
  const [candidates, setCandidates] = useState(true);
  const [status, setStatus] = useState(null);
  const [selected, setSelected] = useState(new Set());
  const [destination, setDestination] = useState('');
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState('');

  // Preferências visuais: Midnight Blue fixo
  const [theme, setTheme] = useState(
    () => localStorage.getItem('buscador-theme') || 'dark'
  );

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    document.documentElement.dataset.brand = 'midnight';

    localStorage.setItem('buscador-theme', theme);
    localStorage.setItem('buscador-brand', 'midnight');
  }, [theme]);

  const choose = async (kind) => {
    try {
      const r = await fetch(`${API}/api/select/${kind}`);
      const data = await r.json();
      if (!r.ok) throw new Error(data.detail || 'Não foi possível abrir o seletor.');
      kind === 'file' ? setReference(data.path) : setFolder(data.path);
    } catch (e) {
      setMessage(e.message);
    }
  };

  const start = async () => {
    if (!reference) {
      setMessage('Selecione a foto de referência.');
      return;
    }

    if (sourceType === 'local' && !folder) {
      setMessage('Selecione a pasta de fotos.');
      return;
    }

    if (sourceType === 'drive' && !driveUrl.trim()) {
      setMessage('Cole o link da pasta do Google Drive.');
      return;
    }

    setSelected(new Set());
    setMessage('');

    const r = await fetch(`${API}/api/search`, {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({
        reference_path: reference,
        folder_path: folder,
        source_type: sourceType,
        drive_url: driveUrl.trim(),
        threshold,
        include_candidates: candidates
      })
    });

    const data = await r.json();
    if (!r.ok) setMessage(data.detail || 'Erro ao iniciar.');
  };

  const validateDrive = async () => {
    if (!driveUrl.trim()) {
      setMessage('Cole o link da pasta do Google Drive.');
      return;
    }

    setDriveInfo('Verificando pasta...');

    try {
      const r = await fetch(`${API}/api/drive/validate`, {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({ drive_url: driveUrl.trim() })
      });

      const data = await r.json();
      if (!r.ok) throw new Error(data.detail || 'Não foi possível acessar a pasta.');
      setDriveInfo(data.message);
      setMessage('');
    } catch (e) {
      setDriveInfo('');
      setMessage(e.message);
    }
  };

  const stop = async () => {
    await fetch(`${API}/api/stop`, { method: 'POST' });
  };

  const chooseDestination = async () => {
    try {
      const r = await fetch(`${API}/api/select/folder`);
      const data = await r.json();
      if (!r.ok) throw new Error(data.detail || 'Seleção cancelada.');
      setDestination(data.path);
    } catch (e) {
      setMessage(e.message);
    }
  };

  const copySelected = async () => {
    if (!destination) {
      setMessage('Escolha a pasta de destino.');
      return;
    }

    const ids = [...selected];
    if (!ids.length) {
      setMessage('Selecione pelo menos uma foto.');
      return;
    }

    const r = await fetch(`${API}/api/copy`, {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({ result_ids: ids, destination })
    });

    const data = await r.json();
    if (!r.ok) setMessage(data.detail || 'Erro ao copiar.');
    else setMessage(`${data.copied} foto(s) copiada(s) com sucesso.`);
  };

  useEffect(() => {
    const timer = setInterval(async () => {
      try {
        const r = await fetch(`${API}/api/status`);
        if (r.ok) {
          const data = await r.json();
          setStatus(data);
          setBusy(data.running);
        }
      } catch {
        setStatus(null);
      }
    }, 500);

    return () => clearInterval(timer);
  }, []);

  const results = status?.results || [];
  const progress = status?.total
    ? Math.round((status.processed / status.total) * 100)
    : 0;

  const matched = useMemo(
    () => results.filter(x => x.matched),
    [results]
  );

  const candidateList = useMemo(
    () => results.filter(x => !x.matched),
    [results]
  );

  const toggle = (id) => {
    setSelected(prev => {
      const next = new Set(prev);
      next.has(id) ? next.delete(id) : next.add(id);
      return next;
    });
  };

  return (
    <div className="app">
      <header className="topbar">
        <div className="brand">
          <div className="brandIcon">
            <Camera size={22}/>
          </div>

          <div>
            <strong>Busca de Fotos</strong>
            <span>Reconhecimento facial</span>
          </div>
        </div>

        <div className="headerRight">
          <div className="appearanceControls">
            <button
              className="themeToggle"
              onClick={() => setTheme(theme === 'dark' ? 'light' : 'dark')}
              aria-label={theme === 'dark' ? 'Ativar tema claro' : 'Ativar tema escuro'}
              title={theme === 'dark' ? 'Ativar tema claro' : 'Ativar tema escuro'}
            >
              {theme === 'dark' ? <Sun size={17}/> : <Moon size={17}/>}
              <span>{theme === 'dark' ? 'Claro' : 'Escuro'}</span>
            </button>
          </div>

          <div className="engineBadge">YuNet + SFace</div>
        </div>
      </header>

      <main className="container">
        <section className="hero">
          <div>
            <p className="eyebrow">LOCAL / GOOGLE DRIVE • CPU</p>
            <h1>Encontre fotos da mesma pessoa.</h1>
            <p>
              Selecione uma foto de referência e pesquise em uma pasta do
              computador ou em uma pasta pública do Google Drive. YuNet detecta
              os rostos e SFace compara as identidades.
            </p>
          </div>
        </section>

        <section className="grid">
          <div className="panel">
            <div className="panelTitle">
              <Camera size={18}/> 1. Foto de referência
            </div>

            <button className="selectButton" onClick={() => choose('file')}>
              <ImageIcon size={20}/>
              <span>{reference ? 'Trocar foto' : 'Selecionar foto'}</span>
            </button>

            <div className="path">
              {reference || 'Nenhuma foto selecionada'}
            </div>
          </div>

          <div className="panel">
            <div className="panelTitle">
              <FolderOpen size={18}/> 2. Origem das fotos
            </div>

            <div className="sourceTabs">
              <button
                className={sourceType === 'local' ? 'sourceTab active' : 'sourceTab'}
                onClick={() => {
                  setSourceType('local');
                  setDriveInfo('');
                }}
              >
                <FolderOpen size={17}/> Pasta do computador
              </button>

              <button
                className={sourceType === 'drive' ? 'sourceTab active' : 'sourceTab'}
                onClick={() => setSourceType('drive')}
              >
                <Cloud size={17}/> Google Drive
              </button>
            </div>

            {sourceType === 'local' ? (
              <>
                <button
                  className="selectButton"
                  onClick={() => choose('folder')}
                >
                  <FolderOpen size={20}/>
                  <span>{folder ? 'Trocar pasta' : 'Selecionar pasta'}</span>
                </button>

                <div className="path">
                  {folder || 'Nenhuma pasta selecionada'}
                </div>
              </>
            ) : (
              <>
                <input
                  className="driveInput"
                  value={driveUrl}
                  onChange={e => {
                    setDriveUrl(e.target.value);
                    setDriveInfo('');
                  }}
                  placeholder="Cole aqui o link da pasta do Google Drive"
                />

                <div className="driveHint">
                  A pasta precisa estar compartilhada como
                  <b> Qualquer pessoa com o link</b>. Leitor já é suficiente;
                  Editor também funciona.
                </div>

                <div className="driveActions">
                  <button className="secondary" onClick={validateDrive}>
                    <Cloud size={16}/> Verificar pasta
                  </button>

                  {driveInfo && <span>{driveInfo}</span>}
                </div>
              </>
            )}
          </div>
        </section>

        <section className="panel settings">
          <div className="panelTitle">
            <Gauge size={18}/> Configurações
          </div>

          <div className="settingRow">
            <div>
              <strong>Sensibilidade</strong>
              <p>
                Maior valor = mais rigor para considerar uma foto como
                correspondência.
              </p>
            </div>

            <div className="rangeWrap">
              <input
                type="range"
                min="0.28"
                max="0.60"
                step="0.01"
                value={threshold}
                onChange={e => setThreshold(Number(e.target.value))}
              />

              <b>{threshold.toFixed(2)}</b>
            </div>
          </div>

          <label className="check">
            <input
              type="checkbox"
              checked={candidates}
              onChange={e => setCandidates(e.target.checked)}
            />
            Mostrar candidatos próximos
          </label>

          <div className="actions">
            {!busy ? (
              <button className="primary" onClick={start}>
                <Search size={19}/> Iniciar busca
              </button>
            ) : (
              <button className="danger" onClick={stop}>
                <Square size={17}/> Parar busca
              </button>
            )}
          </div>
        </section>

        {status && (
          <section className="panel progressPanel">
            <div className="progressHead">
              <div>
                <strong>{status.message}</strong>
                <span>
                  {status.processed} / {status.total || 0} imagens
                </span>
              </div>

              <b>{progress}%</b>
            </div>

            <div className="bar">
              <div style={{width: `${progress}%`}}/>
            </div>

            <div className="stats">
              <span>
                <CheckCircle2 size={16}/> {matched.length} correspondências
              </span>

              <span>
                <Users size={16}/> {candidateList.length} candidatos
              </span>

              <span>
                <ImageIcon size={16}/> {status.errors || 0} falhas
              </span>

              {status.source === 'drive' &&
                (status.download_retries || 0) > 0 && (
                <span title="Tentativas extras feitas automaticamente durante os downloads">
                  <RefreshCw size={16}/> {status.download_retries} tentativas extras
                </span>
              )}
            </div>

            {status.source === 'drive' &&
              status.errors > 0 &&
              !status.running && (
              <div className="errorHint">
                {status.errors} arquivo(s) não puderam ser baixados/abertos
                mesmo após as tentativas automáticas.
              </div>
            )}
          </section>
        )}

        {message && (
          <div className="notice">
            <AlertCircle size={18}/>{message}
          </div>
        )}

        <section className="resultsHeader">
          <div>
            <h2>Resultados</h2>
            <p>{matched.length} correspondência(s) encontrada(s)</p>
          </div>

          <button
            className="secondary"
            onClick={() => setSelected(new Set(matched.map(x => x.id)))}
            disabled={!matched.length}
          >
            Selecionar correspondências
          </button>
        </section>

        <section className="results">
          {results.length === 0 ? (
            <div className="empty">
              <ImageIcon size={34}/>
              <strong>Nenhum resultado ainda</strong>
              <span>Os resultados aparecerão aqui após a busca.</span>
            </div>
          ) : (
            results.map(item => (
              <article
                className={`card ${item.matched ? 'matched' : 'candidate'}`}
                key={item.id}
              >
                <label className="cardCheck">
                  <input
                    type="checkbox"
                    checked={selected.has(item.id)}
                    onChange={() => toggle(item.id)}
                  />
                </label>

                <img
                  src={`${API}/api/image?path=${encodeURIComponent(item.full_path)}`}
                  alt=""
                />

                <div className="cardBody">
                  <strong title={item.relative_path}>{item.name}</strong>
                  <span>{item.relative_path}</span>

                  <div className="score">
                    Similaridade: <b>{item.score.toFixed(3)}</b>
                  </div>

                  <small>{item.face_count} rosto(s) detectado(s)</small>
                </div>
              </article>
            ))
          )}
        </section>

        <section className="panel copyPanel">
          <div className="panelTitle">
            <Copy size={18}/> Copiar fotos selecionadas
          </div>

          <div className="copyRow">
            <div className="path">
              {destination || 'Nenhuma pasta de destino selecionada'}
            </div>

            <button className="secondary" onClick={chooseDestination}>
              Escolher destino
            </button>

            <button
              className="primary"
              onClick={copySelected}
              disabled={!selected.size}
            >
              <Copy size={17}/> Copiar ({selected.size})
            </button>
          </div>
        </section>

        <footer>
          <span>YuNet + SFace • local + Google Drive</span>

          <button onClick={() => window.location.reload()}>
            <RefreshCw size={15}/> Atualizar
          </button>
        </footer>
      </main>
    </div>
  );
}

createRoot(document.getElementById('root')).render(<App />);
