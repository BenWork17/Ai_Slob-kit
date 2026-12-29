import { useEffect, useState } from 'react';
import { createRoot } from 'react-dom/client';
import mermaid from 'mermaid';
import {
  addEdge, Background, Controls, Handle, MarkerType, Position, ReactFlow, useEdgesState, useNodesState,
} from '@xyflow/react';
import '@xyflow/react/dist/style.css';
import './deck.css';

const DIAGRAM = `flowchart LR
  Brief["Yêu cầu"] --> Choice{"Người xem cần gì?"}
  Choice -->|Đọc quan hệ| Map["Sơ đồ · Mermaid"]
  Choice -->|Chỉnh luồng| Flow["Workflow · React Flow"]
  Choice -->|Hiểu diễn tiến| Film["Animation · Manim"]
  Map --> Check["Kiểm chứng"]
  Flow --> Check
  Film --> Check
  Check --> Deck["Slide HTML"]
  classDef focus fill:#d1eadd,stroke:#246252,color:#122a2e;
  class Choice,Check,Deck focus;`;

const STAGES = [
  { id: 'brief', kind: 'Đầu vào', title: 'Yêu cầu', description: 'Chốt mục đích, người xem và dạng đầu ra.', order: 0, x: 0, y: 38 },
  { id: 'source', kind: 'Đầu vào', title: 'Nguồn dữ liệu', description: 'Gắn dữ liệu và quan hệ vào nguồn có thể kiểm tra.', order: 0, x: 0, y: 165 },
  { id: 'compose', kind: 'Xử lý', title: 'Dựng nội dung', description: 'Chọn biểu đồ, sơ đồ hay mô phỏng theo mục đích.', order: 1, x: 205, y: 101 },
  { id: 'verify', kind: 'Cổng kiểm tra', title: 'Kiểm chứng', description: 'Kiểm tra nguồn, đơn vị, đường nối, bố cục và thao tác.', order: 2, x: 410, y: 101 },
  { id: 'publish', kind: 'Đầu ra', title: 'Slide HTML', description: 'Xuất file tự chứa sau khi qua các bước kiểm tra.', order: 3, x: 615, y: 101 },
];

const CONNECTIONS = [['brief', 'compose'], ['source', 'compose'], ['compose', 'verify'], ['verify', 'publish']];
const EDGE_STYLE = { type: 'smoothstep', markerEnd: { type: MarkerType.ArrowClosed } };

const TOOL_GROUPS = [
  { label: 'Sơ đồ và workflow', tools: ['Mermaid', 'D2', 'React Flow', 'ELK.js'] },
  { label: 'Biểu đồ dữ liệu', tools: ['ECharts', 'Recharts'] },
  { label: 'Chuyển động và 3D', tools: ['Motion', 'GSAP', 'Manim', 'Three.js'] },
  { label: 'UI và kiểm thử', tools: ['shadcn/ui', 'Playwright', 'axe-core'] },
];

const CHECKS = [
  { title: 'Nguồn và dữ kiện', detail: 'Số, đơn vị và quan hệ có nguồn hoặc nhãn mô phỏng.' },
  { title: 'Bố cục và chữ', detail: 'Một thông điệp mỗi slide, chữ đọc được, không tràn khung.' },
  { title: 'Biểu đồ và đường nối', detail: 'Mốc 0 đúng, nhãn rõ, không ám chỉ quan hệ ngoài nguồn.' },
  { title: 'Bàn phím và chuyển động', detail: 'Có focus rõ, thao tác thay thế và điều khiển video.' },
  { title: 'Bản bàn giao', detail: 'Mở offline, kiểm thử tương tác và ghi rõ phần còn hạn chế.' },
];

const SLIDES = [
  { id: 'intro', label: 'Mở đầu', notes: 'Giới thiệu ba loại đầu ra. Mermaid giải thích cấu trúc. React Flow cho người xem sửa cấu trúc. Manim diễn giải thay đổi theo thời gian.' },
  { id: 'architecture', label: 'Kiến trúc', notes: 'Đi từ nhu cầu của người xem. Mỗi nhánh chọn một công cụ phù hợp rồi đưa kết quả qua cùng một cổng kiểm chứng.' },
  { id: 'workflow', label: 'Workflow', notes: 'Chọn một node để xem mô tả. Thử kéo node, nối một bước tiến tới hoặc dùng biểu mẫu bên phải để nối bằng bàn phím. Đây là workflow minh họa.' },
  { id: 'animation', label: 'Manim', notes: 'Video im lặng và do người xem chủ động phát. Bốn bước lần lượt là yêu cầu, cấu trúc, kiểm chứng và xuất bản.' },
  { id: 'data', label: 'Dữ liệu', notes: 'Biểu đồ đếm các tên trong danh sách ưu tiên được cung cấp. Mỗi công cụ được đếm đúng một lần, theo một nhóm.' },
  { id: 'checks', label: 'Quy tắc', notes: 'Các ô này dành cho người duyệt. Chỉ tích sau khi trực tiếp kiểm tra và ghi nhận kết quả hoặc giới hạn còn lại.' },
];

mermaid.initialize({
  startOnLoad: false,
  securityLevel: 'strict',
  theme: 'base',
  flowchart: { htmlLabels: false, nodeSpacing: 25, rankSpacing: 34, curve: 'linear' },
  themeVariables: { fontFamily: 'Arial, sans-serif', fontSize: '16px', primaryColor: '#f8f4e9', primaryTextColor: '#14282c', primaryBorderColor: '#74978c', lineColor: '#516962', edgeLabelBackground: '#f5f1e8' },
});

function newNodes() {
  return STAGES.map(stage => ({ id: stage.id, type: 'stage', position: { x: stage.x, y: stage.y }, deletable: false, data: stage }));
}

function newEdges() {
  return CONNECTIONS.map(([source, target]) => ({ id: `${source}-${target}`, source, target, ...EDGE_STYLE }));
}

function SlideHeading({ label, title, children }) {
  return (
    <header className="slide-heading">
      <p className="eyebrow">{label}</p>
      <h2>{title}</h2>
      {children && <p className="lede">{children}</p>}
    </header>
  );
}

function Intro() {
  return (
    <div className="hero slide-content">
      <div className="hero-copy">
        <p className="eyebrow">Frontend Design Kit</p>
        <h1>Thiết kế đúng.<br /><em>Trực quan rõ.</em></h1>
        <p>Từ sơ đồ giải thích đến workflow tương tác và đoạn phim mô phỏng.</p>
      </div>
      <div className="hero-map" aria-label="Ba lớp trực quan hóa">
        <div className="map-source"><span className="map-dot" />Yêu cầu trực quan</div>
        <div className="map-path">
          <div><strong>Mermaid</strong><span>Đọc quan hệ</span></div>
          <div><strong>React Flow</strong><span>Chỉnh luồng</span></div>
          <div><strong>Manim</strong><span>Hiểu diễn tiến</span></div>
        </div>
        <div className="map-target"><span className="map-dot" />Slide HTML đã kiểm chứng</div>
      </div>
    </div>
  );
}

const architectureRenders = new Map();
function Architecture() {
  const [diagram, setDiagram] = useState({ svg: '', error: false });
  const [compact, setCompact] = useState(() => window.matchMedia('(max-width: 620px)').matches);
  useEffect(() => {
    const query = window.matchMedia('(max-width: 620px)');
    const update = event => setCompact(event.matches);
    query.addEventListener('change', update);
    return () => query.removeEventListener('change', update);
  }, []);

  useEffect(() => {
    let active = true;
    const orientation = compact ? 'TD' : 'LR';
    if (!architectureRenders.has(orientation)) {
      const source = DIAGRAM.replace('flowchart LR', `flowchart ${orientation}`);
      architectureRenders.set(orientation, mermaid.render(`tool-architecture-${orientation}`, source));
    }
    architectureRenders.get(orientation).then(({ svg }) => {
      if (active) setDiagram({ svg, error: false });
    }).catch(error => {
      architectureRenders.delete(orientation);
      console.error('Mermaid rendering failed', error);
      if (active) setDiagram({ svg: '', error: true });
    });
    return () => { active = false; };
  }, [compact]);

  return (
    <div className="slide-content stack">
      <SlideHeading label="Mermaid · Kiến trúc lựa chọn" title="Bắt đầu từ nhu cầu người xem" />
      <div className="diagram-panel">
        {diagram.svg
          ? <div className="mermaid-diagram" role="img" aria-label="Yêu cầu phân thành ba nhánh: đọc quan hệ bằng Mermaid, chỉnh luồng bằng React Flow và hiểu diễn tiến bằng Manim. Ba nhánh qua kiểm chứng trước khi xuất HTML." dangerouslySetInnerHTML={{ __html: diagram.svg }} />
          : <p role="status">{diagram.error ? 'Sơ đồ không render được. Luồng tổng quát: Yêu cầu → Chọn công cụ → Kiểm chứng → Slide HTML.' : 'Đang dựng sơ đồ…'}</p>}
      </div>
      <p className="slide-caption">Ba cách thể hiện dùng chung một bước kiểm chứng trước khi xuất bản.</p>
    </div>
  );
}

function StageNode({ data, selected }) {
  return (
    <div className={`flow-node flow-node--${data.id}${selected ? ' flow-node--selected' : ''}`}>
      {data.order > 0 && <Handle type="target" position={Position.Left} />}
      <span>{data.kind}</span><strong>{data.title}</strong>
      {data.order < 3 && <Handle type="source" position={Position.Right} />}
    </div>
  );
}

const nodeTypes = { stage: StageNode };

function Workflow({ graph }) {
  const [selected, setSelected] = useState('compose');
  const [target, setTarget] = useState('');
  const [message, setMessage] = useState('');
  const active = STAGES.find(stage => stage.id === selected);

  function canConnect({ source, target: destination }) {
    const start = STAGES.find(stage => stage.id === source);
    const end = STAGES.find(stage => stage.id === destination);
    return Boolean(start && end && start.order < end.order
      && !graph.edges.some(edge => edge.source === source && edge.target === destination));
  }

  function connect(connection) {
    if (!canConnect(connection)) return;
    graph.setEdges(edges => addEdge({ ...connection, ...EDGE_STYLE }, edges));
    setTarget('');
    setMessage('Đã thêm đường nối.');
  }

  function selectStage(id) {
    setSelected(id);
    setTarget('');
    setMessage('');
  }

  function reset() {
    graph.setNodes(newNodes());
    graph.setEdges(newEdges());
    selectStage('compose');
    setMessage('Đã khôi phục workflow mẫu.');
  }

  const targets = STAGES.filter(stage => canConnect({ source: selected, target: stage.id }));

  return (
    <div className="slide-content stack workflow">
      <SlideHeading label="React Flow · Workflow mẫu" title="Dựng và thử luồng" />
      <div className="workflow-layout">
        <div className="flow-canvas" role="region" aria-label="Sơ đồ có thể kéo node và nối cổng">
          <ReactFlow
            nodes={graph.nodes} edges={graph.edges} nodeTypes={nodeTypes}
            onNodesChange={graph.onNodesChange} onEdgesChange={graph.onEdgesChange}
            onNodeClick={(_, node) => selectStage(node.id)} onConnect={connect}
            isValidConnection={canConnect} fitView fitViewOptions={{ padding: 0.2, maxZoom: 1.25 }}
            minZoom={0.2} maxZoom={2} proOptions={{ hideAttribution: true }}
          >
            <Background gap={20} size={1} color="#aec2b9" />
            <Controls showInteractive={false} />
          </ReactFlow>
        </div>
        <aside className="inspector" aria-label="Chi tiết node và thao tác nối">
          <label className="field-label" htmlFor="source-node">Node nguồn</label>
          <select id="source-node" value={selected} onChange={event => selectStage(event.target.value)}>
            {STAGES.map(stage => <option key={stage.id} value={stage.id}>{stage.title}</option>)}
          </select>
          <p>{active.description}</p>
          <label className="field-label" htmlFor="target-node">Node đích</label>
          <select id="target-node" value={target} disabled={!targets.length} onChange={event => setTarget(event.target.value)}>
            <option value="">{targets.length ? 'Chọn bước phía sau' : 'Không còn liên kết phù hợp'}</option>
            {targets.map(stage => <option key={stage.id} value={stage.id}>{stage.title}</option>)}
          </select>
          <div className="inspector-actions">
            <button className="primary" type="button" disabled={!target} onClick={() => connect({ source: selected, target })}>Nối node</button>
            <button type="button" onClick={reset}>Đặt lại</button>
          </div>
          <span className="feedback" role="status">{message}</span>
        </aside>
      </div>
      <p className="slide-caption">Kéo node hoặc dùng ô chọn để nối bằng bàn phím. Mô hình minh họa giữ liên kết theo thứ tự các bước.</p>
    </div>
  );
}

function Animation() {
  return (
    <div className="slide-content animation-layout">
      <SlideHeading label="Manim · Animation dựng sẵn" title="Thấy thứ tự, hiểu quy trình">Mỗi bước sáng lên khi đến lượt kiểm tra.</SlideHeading>
      <video aria-label="Manim mô phỏng bốn bước thiết kế slide" controls playsInline preload="metadata" src={__MANIM_VIDEO__} poster={__MANIM_POSTER__} />
      <p className="slide-caption">Trình tự: Yêu cầu → Cấu trúc → Kiểm chứng → Xuất bản.</p>
    </div>
  );
}

function DataChart() {
  const total = TOOL_GROUPS.reduce((sum, group) => sum + group.tools.length, 0);
  const max = Math.max(...TOOL_GROUPS.map(group => group.tools.length));
  return (
    <div className="slide-content stack data-slide">
      <SlideHeading label="Phạm vi tích hợp" title={`${total} công cụ theo 4 nhóm`}>Đơn vị: số công cụ trong danh sách ưu tiên.</SlideHeading>
      <figure className="stat-chart" aria-label="Biểu đồ số công cụ theo nhóm">
        {TOOL_GROUPS.map(group => (
          <div className="stat-row" key={group.label}>
            <span>{group.label}</span>
            <div className="stat-track" aria-hidden="true"><div className="stat-bar" style={{ width: `${group.tools.length / max * 100}%` }} /></div>
            <strong>{group.tools.length}</strong>
            <small>{group.tools.join(' · ')}</small>
          </div>
        ))}
        <div className="stat-scale" aria-hidden="true">
          {Array.from({ length: max + 1 }, (_, value) => <span key={value}>{value}</span>)}
        </div>
      </figure>
      <p className="slide-caption">Nguồn: bảng công cụ ưu tiên do người dùng cung cấp.</p>
    </div>
  );
}

function Rules({ checked, setChecked }) {
  return (
    <div className="slide-content stack">
      <SlideHeading label="Kiểm tra trước khi bàn giao" title="Đẹp phải kiểm chứng được" />
      <div className="review-layout">
        <ul className="checklist">
          {CHECKS.map(({ title, detail }, index) => (
            <li key={title}>
              <label>
                <input type="checkbox" checked={checked[index]} onChange={event => {
                  const value = event.target.checked;
                  setChecked(items => items.map((item, position) => position === index ? value : item));
                }} />
                <span><strong>{title}</strong><small>{detail}</small></span>
              </label>
            </li>
          ))}
        </ul>
        <aside className="review-status">
          <p className="eyebrow">Phiên duyệt của bạn</p>
          <output>{checked.filter(Boolean).length}<span> / {CHECKS.length}</span></output>
          <p>Tích từng mục sau khi đối chiếu đầu ra.</p>
        </aside>
      </div>
    </div>
  );
}

function Deck() {
  const [index, setIndex] = useState(0);
  const [showNotes, setShowNotes] = useState(false);
  const [checked, setChecked] = useState(() => CHECKS.map(() => false));
  const [nodes, setNodes, onNodesChange] = useNodesState(newNodes());
  const [edges, setEdges, onEdgesChange] = useEdgesState(newEdges());
  const [screenMessage, setScreenMessage] = useState('');
  const graph = { nodes, edges, setNodes, setEdges, onNodesChange, onEdgesChange };
  const active = SLIDES[index];

  function move(delta) {
    setIndex(current => Math.max(0, Math.min(SLIDES.length - 1, current + delta)));
  }

  useEffect(() => {
    function keydown(event) {
      if (event.ctrlKey || event.metaKey || event.altKey || event.defaultPrevented) return;
      if (event.target instanceof Element && event.target.closest('select, input, textarea, video, .react-flow')) return;
      if (event.key === 'ArrowLeft' || event.key === 'ArrowRight') {
        event.preventDefault();
        move(event.key === 'ArrowLeft' ? -1 : 1);
      }
      if (!event.repeat && event.key.toLowerCase() === 'n') setShowNotes(value => !value);
    }
    document.addEventListener('keydown', keydown);
    return () => document.removeEventListener('keydown', keydown);
  }, []);

  async function toggleFullscreen() {
    try {
      if (document.fullscreenElement) await document.exitFullscreen();
      else await document.documentElement.requestFullscreen();
      setScreenMessage('');
    } catch {
      setScreenMessage('Trình duyệt chưa cho phép toàn màn hình.');
    }
  }

  const content = [<Intro />, <Architecture />, <Workflow graph={graph} />, <Animation />, <DataChart />, <Rules checked={checked} setChecked={setChecked} />];

  return (
    <main className="shell">
      <header className="topbar">
        <p className="wordmark"><span aria-hidden="true" />SLIDE LAB</p>
        <div className="controls">
          <button type="button" onClick={() => setShowNotes(value => !value)} aria-pressed={showNotes}>Lời dẫn <kbd>N</kbd></button>
          <button type="button" onClick={toggleFullscreen}>Toàn màn hình</button>
        </div>
      </header>
      {screenMessage && <p className="notice" role="status">{screenMessage}</p>}

      <section className={`slide slide--${active.id}`} aria-label={`Slide ${index + 1}: ${active.label}`} key={active.id}>
        {content[index]}
      </section>
      {showNotes && <aside className="speaker-notes"><strong>Lời dẫn</strong><p>{active.notes}</p></aside>}

      <nav className="deck-navigation" aria-label="Điều hướng slide">
        <div className="slide-links">
          {SLIDES.map((slide, position) => (
            <button type="button" key={slide.id} onClick={() => setIndex(position)} aria-current={index === position ? 'page' : undefined}>
              <span>{String(position + 1).padStart(2, '0')}</span>{slide.label}
            </button>
          ))}
        </div>
        <div className="controls paging">
          <button type="button" onClick={() => move(-1)} disabled={index === 0} aria-label="Slide trước">←</button>
          <span role="status">{index + 1} / {SLIDES.length}</span>
          <button type="button" onClick={() => move(1)} disabled={index === SLIDES.length - 1} aria-label="Slide sau">→</button>
        </div>
      </nav>
    </main>
  );
}

createRoot(document.getElementById('app')).render(<Deck />);
