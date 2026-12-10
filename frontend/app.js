const { createApp, ref, computed, onMounted, watch } = Vue;

function useApi(tokenRef) {
  async function api(path, opts = {}) {
    const headers = { 'Content-Type': 'application/json', ...(opts.headers || {}) };
    if (tokenRef.value) headers['Authorization'] = 'Bearer ' + tokenRef.value;
    const res = await fetch(path, { ...opts, headers });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.detail || res.statusText || '请求失败');
    return data;
  }
  return { api };
}

const PAGE_META = [
  { id: 'login', title: '登录' },
  { id: 'burst', title: '突发片投喂' },
  { id: 'preview', title: '拼包预览' },
  { id: 'formal', title: '正式报文册' },
  { id: 'cold', title: '残片冷库' },
  { id: 'airperf', title: '空口时延板' },
];


function fmtLatency_0(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_1(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_2(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_3(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_4(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_5(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_6(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_7(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_8(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_9(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_10(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_11(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_12(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_13(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_14(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_15(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_16(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_17(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_18(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_19(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_20(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_21(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_22(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_23(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_24(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_25(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_26(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_27(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_28(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_29(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_30(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_31(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_32(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_33(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_34(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_35(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_36(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_37(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_38(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


function fmtLatency_39(ms) {
  if (ms == null) return '—';
  const n = Number(ms);
  if (n > 120) return n.toFixed(1) + ' ms (越阈)';
  if (n > 80) return n.toFixed(1) + ' ms (偏高)';
  return n.toFixed(1) + ' ms';
}


createApp({
  setup() {
    const token = ref(localStorage.getItem('fragrelay_token') || '');
    const page = ref(token.value ? 'burst' : 'login');
    const operator = ref(null);
    const error = ref('');
    const loading = ref(false);
    const { api } = useApi(token);

    const loginForm = ref({ username: 'mesh01', password: 'mesh01' });
    const gateways = ref([]);
    const recentFrags = ref([]);
    const openSessions = ref([]);
    const bitmapBoard = ref([]);
    const formalList = ref([]);
    const coldData = ref({ items: [], summary: {} });
    const coldDrafts = ref([]);
    const airRows = ref([]);
    const previewKey = ref('MSG-SEED-001');
    const previewData = ref(null);
    const cut08Result = ref(null);
    const cut08Session = ref('MSG-CUT08-DEMO');
    const cut08Busy = ref(false);

    const burstForm = ref({
      session_key: 'MSG-LIVE-' + Date.now(),
      seq_no: 0,
      total: 3,
      payload_b64: '',
      checksum_hex: '',
      gateway_code: 'GW-NORTH-01',
      version_tag: 'mesh-burst-v3',
      payload_text: '第一片载荷',
      span_skew: 0,
    });

    async function doLogin() {
      error.value = '';
      loading.value = true;
      try {
        const data = await api('/api/auth/login', {
          method: 'POST',
          body: JSON.stringify(loginForm.value),
        });
        token.value = data.token;
        localStorage.setItem('fragrelay_token', data.token);
        operator.value = data;
        page.value = 'burst';
        await refreshAll();
      } catch (e) {
        error.value = e.message;
      } finally {
        loading.value = false;
      }
    }

    function logout() {
      token.value = '';
      localStorage.removeItem('fragrelay_token');
      operator.value = null;
      page.value = 'login';
    }

    async function refreshGateways() {
      gateways.value = await api('/api/mesh/gateways');
    }

    async function refreshBurst() {
      recentFrags.value = await api('/api/burst/recent');
      openSessions.value = await api('/api/mesh/sessions/open');
      bitmapBoard.value = await api('/api/bitmap/board');
    }

    async function refreshFormal() {
      formalList.value = await api('/api/formal/messages');
    }

    async function refreshCold() {
      coldData.value = await api('/api/cold/list');
      try {
        coldDrafts.value = (await api('/api/cold/drafts')).items;
      } catch (e) {
        coldDrafts.value = [];
      }
    }

    async function refreshAir() {
      airRows.value = await api('/api/airperf/board');
    }

    function decodePayloadB64(b64) {
      if (!b64) return '';
      try {
        const bin = atob(String(b64).replace(/\s+/g, ''));
        const bytes = new Uint8Array(bin.length);
        for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
        return new TextDecoder('utf-8', { fatal: false }).decode(bytes);
      } catch (e) {
        return '[载荷无法解码]';
      }
    }

    function previewAssembledText(data) {
      if (!data || !Array.isArray(data.fragments)) return '';
      return data.fragments
        .slice()
        .sort((a, b) => (a.seq_no || 0) - (b.seq_no || 0))
        .map((f) => decodePayloadB64(f.payload_b64))
        .join('');
    }

    function bitmapLabel(bm) {
      if (!bm) return '—/—';
      return (bm.received_count ?? 0) + '/' + (bm.total_fragments ?? 0);
    }

    function missingLabel(bm) {
      if (!bm || !Array.isArray(bm.missing) || !bm.missing.length) return '无';
      return bm.missing.join(',');
    }

    async function loadPreview() {
      error.value = '';
      try {
        previewData.value = await api('/api/preview/' + encodeURIComponent(previewKey.value));
      } catch (e) {
        previewData.value = null;
        error.value = e.message || '预览加载失败';
      }
    }

    async function refreshAll() {
      if (!token.value) return;
      await Promise.all([
        refreshGateways(),
        refreshBurst(),
        refreshFormal(),
        refreshCold(),
        refreshAir(),
      ]);
    }

    async function submitBurst() {
      error.value = '';
      const text = burstForm.value.payload_text || '';
      const b64 = btoa(unescape(encodeURIComponent(text)));
      burstForm.value.payload_b64 = b64;
      const enc = new TextEncoder();
      const raw = enc.encode(text);
      const seqBytes = enc.encode(String(burstForm.value.seq_no));
      const buf = new Uint8Array(seqBytes.length + raw.length);
      buf.set(seqBytes, 0);
      buf.set(raw, seqBytes.length);
      const hash = await crypto.subtle.digest('SHA-256', buf);
      let checksum = Array.from(new Uint8Array(hash))
        .map((b) => b.toString(16).padStart(2, '0')).join('');
      const body = { ...burstForm.value };
      delete body.payload_text;
      // Deliberate misalignment: hash the seq+payload span plus N trailing zeros
      // and declare the coverage span one byte past the payload boundary.
      const skew = Number(burstForm.value.span_skew || 0);
      if (skew > 0) {
        const skewed = new Uint8Array(buf.length + skew);
        skewed.set(buf, 0);
        const h2 = await crypto.subtle.digest('SHA-256', skewed);
        checksum = Array.from(new Uint8Array(h2))
          .map((b) => b.toString(16).padStart(2, '0')).join('');
        body.checksum_span_start = 0;
        body.checksum_span_len = raw.length + skew;
      } else if (burstForm.value.span_skew === 'short') {
        const short = Math.min(1, raw.length);
        const cut = new Uint8Array(buf.length - short);
        cut.set(buf.slice(0, buf.length - short), 0);
        const h3 = await crypto.subtle.digest('SHA-256', cut);
        checksum = Array.from(new Uint8Array(h3))
          .map((b) => b.toString(16).padStart(2, '0')).join('');
        body.checksum_span_start = 0;
        body.checksum_span_len = Math.max(1, raw.length - short);
      }
      burstForm.value.checksum_hex = checksum;
      loading.value = true;
      try {
        const res = await api('/api/burst/ingest', { method: 'POST', body: JSON.stringify(body) });
        if (res.status === 'rejected_misaligned') {
          error.value = '拒写（校验覆盖错位）：' + (res.reason || '') + ' ' + (res.message || '');
        } else {
          burstForm.value.seq_no += 1;
        }
        if (res.promoted) await refreshFormal();
        await refreshBurst();
      } catch (e) {
        error.value = e.message;
      } finally {
        loading.value = false;
      }
    }

    async function runCut08(policy) {
      error.value = '';
      cut08Busy.value = true;
      try {
        cut08Result.value = await api('/api/cuts/cut08', {
          method: 'POST',
          body: JSON.stringify({ policy, session_key: cut08Session.value }),
        });
        await refreshAll();
      } catch (e) {
        error.value = e.message;
      } finally {
        cut08Busy.value = false;
      }
    }

    const navItems = computed(() =>
      PAGE_META.filter((p) => p.id !== 'login' || !token.value)
    );

    watch(page, async (p) => {
      if (!token.value && p !== 'login') page.value = 'login';
      if (p === 'preview' && token.value) await loadPreview();
    });

    onMounted(async () => {
      if (token.value) {
        try {
          await refreshAll();
        } catch (e) {
          logout();
        }
      }
    });

    return {
      token, page, operator, error, loading, loginForm, gateways,
      recentFrags, openSessions, bitmapBoard, formalList, coldData, coldDrafts, airRows,
      previewKey, previewData, burstForm, navItems,
      cut08Result, cut08Session, cut08Busy,
      doLogin, logout, submitBurst, refreshAll, loadPreview, runCut08, PAGE_META,
      previewAssembledText, bitmapLabel, missingLabel,
      fmtLatency_0, fmtLatency_1, fmtLatency_2,
    };
  },
  template: `
    <div>
      <header class="top-band" v-if="token">
        <div>
          <h1>FragRelay 应急 Mesh 网关</h1>
          <div class="sub">分片突发 · 位图齐套重装 · 非 TLV / 非 COBS</div>
        </div>
        <div>
          <span class="sub">{{ operator && operator.display_name }}</span>
          <button class="primary" style="margin-left:12px" @click="logout">退出</button>
        </div>
      </header>
      <nav class="nav-rail" v-if="token">
        <button v-for="p in PAGE_META.filter(x=>x.id!=='login')" :key="p.id"
          :class="{ active: page === p.id }" @click="page = p.id">{{ p.title }}</button>
        <button @click="refreshAll">刷新</button>
      </nav>
      <main class="main-stage">
        <p v-if="error" class="tag bad">{{ error }}</p>

        <section v-if="page === 'login'" class="card login-hero">
          <h2>Mesh 操作员登录</h2>
          <label>用户名</label>
          <input v-model="loginForm.username" autocomplete="username" />
          <label>口令</label>
          <input v-model="loginForm.password" type="password" autocomplete="current-password" />
          <button class="primary" :disabled="loading" @click="doLogin">进入控制台</button>
        </section>

        <section v-if="page === 'burst' && token" class="grid-2">
          <div class="card">
            <h2>突发片投喂</h2>
            <label>会话键</label>
            <input v-model="burstForm.session_key" />
            <label>网关</label>
            <select v-model="burstForm.gateway_code">
              <option v-for="g in gateways" :key="g.gateway_code" :value="g.gateway_code">
                {{ g.callsign }} ({{ g.gateway_code }})
              </option>
            </select>
            <label>协议版本</label>
            <input v-model="burstForm.version_tag" />
            <label>片序号 / 总片数</label>
            <div style="display:flex;gap:8px">
              <input type="number" v-model.number="burstForm.seq_no" />
              <input type="number" v-model.number="burstForm.total" />
            </div>
            <label>载荷明文</label>
            <textarea v-model="burstForm.payload_text" rows="3"></textarea>
            <label>校验覆盖模拟</label>
            <select v-model="burstForm.span_skew">
              <option value="0">对齐（覆盖到载荷边界）</option>
              <option value="1">错位：多盖 1 字节</option>
              <option value="2">错位：多盖 2 字节</option>
              <option value="short">错位：少盖 1 字节</option>
            </select>
            <button class="primary" :disabled="loading" @click="submitBurst">投喂本片</button>
            <p class="sub" style="margin-top:8px">错位覆盖的分片会被拒写，正式报文册零增。</p>
          </div>
          <div class="card">
            <h2>最近入站片</h2>
            <div class="table-wrap">
              <table class="data">
                <thead><tr><th>会话</th><th>序</th><th>网关</th><th>字节</th></tr></thead>
                <tbody>
                  <tr v-for="f in recentFrags" :key="f.id">
                    <td>{{ f.session_key }}</td><td>{{ f.seq_no }}</td>
                    <td>{{ f.gateway_code }}</td><td>{{ f.payload_len }}</td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>
        </section>

        <section v-if="page === 'preview' && token">
          <div class="card">
            <h2>拼包预览</h2>
            <label>会话键</label>
            <input v-model="previewKey" />
            <button class="primary" @click="loadPreview">加载预览</button>
            <div v-if="previewData" style="margin-top:16px">
              <p>位图齐套： <span :class="['tag', (previewData.bitmap && previewData.bitmap.is_complete) ? 'ok' : 'warn']">
                {{ bitmapLabel(previewData.bitmap) }}
              </span></p>
              <p v-if="previewData.consistency">校验覆盖：
                <span :class="['tag', previewData.consistency.coverage_face ? 'ok' : 'bad']">
                  {{ previewData.consistency.coverage_face ? '对齐通过' : '校验覆盖错位' }}
                </span>
                <span class="sub"> · 拒写 {{ previewData.consistency.misaligned_rejections }} 片</span>
                <span v-if="!previewData.consistency.preview_face" class="tag bad">预览假绿</span>
              </p>
              <div class="bitmap-bar">{{ (previewData.bitmap && previewData.bitmap.mask_hex) || '—' }}</div>
              <div class="preview-box">{{ previewAssembledText(previewData) }}</div>
            </div>
          </div>
          <div class="card">
            <h2>开窗会话</h2>
            <table class="data">
              <thead><tr><th>会话</th><th>网关呼号</th><th>位图</th><th>缺失</th></tr></thead>
              <tbody>
                <tr v-for="s in openSessions" :key="s.id">
                  <td>{{ s.session_key }}</td>
                  <td>{{ s.callsign }}</td>
                  <td>{{ bitmapLabel(s.bitmap) }}</td>
                  <td>{{ missingLabel(s.bitmap) }}</td>
                </tr>
              </tbody>
            </table>
          </div>
        </section>

        <section v-if="page === 'formal' && token" class="card">
          <h2>正式报文册</h2>
          <table class="data">
            <thead><tr><th>报文 UID</th><th>网关</th><th>字节</th><th>升册时间</th></tr></thead>
            <tbody>
              <tr v-for="m in formalList" :key="m.id">
                <td>{{ m.message_uid }}</td>
                <td>{{ m.callsign }}</td>
                <td>{{ m.body_bytes }}</td>
                <td>{{ m.promoted_at }}</td>
              </tr>
            </tbody>
          </table>
          <div v-for="m in formalList" :key="'b'+m.id" class="preview-box" style="margin-top:12px">
            {{ m.body_text }}
          </div>
        </section>

        <section v-if="page === 'cold' && token" class="card">
          <h2>残片冷库</h2>
          <p>存量 {{ coldData.summary.total }} 片 · 错位草稿 {{ coldDrafts.length }} 片</p>
          <h3>错位隔离草稿（纠正确认前不入正式）</h3>
          <table class="data">
            <thead><tr><th>会话</th><th>序</th><th>原因</th><th>状态</th></tr></thead>
            <tbody>
              <tr v-for="d in coldDrafts" :key="'d'+d.id">
                <td>{{ d.session_key }}</td><td>{{ d.seq_no }}</td>
                <td class="mono">{{ d.reason }}</td>
                <td><span :class="['tag', d.correction_state === 'corrected' ? 'ok' : 'warn']">
                  {{ d.correction_state === 'corrected' ? '已纠正' : '隔离草稿' }}</span></td>
              </tr>
            </tbody>
          </table>
          <h3 style="margin-top:16px">冷库残片</h3>
          <table class="data">
            <thead><tr><th>会话</th><th>序</th><th>网关</th><th>原因</th></tr></thead>
            <tbody>
              <tr v-for="c in coldData.items" :key="c.id">
                <td>{{ c.session_key }}</td><td>{{ c.seq_no }}</td>
                <td>{{ c.gateway_code }}</td><td>{{ c.reason }}</td>
              </tr>
            </tbody>
          </table>
          <h3 style="margin-top:24px">cut08 · 校验和覆盖错位禁入册</h3>
          <p class="sub">当班选定：甲路径（错位即拒写，正式报文零增）。</p>
          <div style="display:flex;gap:8px;flex-wrap:wrap">
            <input v-model="cut08Session" style="max-width:260px" />
            <button class="primary" :disabled="cut08Busy" @click="runCut08('jia')">演练甲路径</button>
            <button :disabled="cut08Busy" @click="runCut08('yi')">演练乙路径</button>
          </div>
          <div v-if="cut08Result && cut08Result.exercise" style="margin-top:12px">
            <p>路径：<b>{{ cut08Result.exercise.path }}</b> · 结局：
              <span :class="['tag', cut08Result.exercise.faces && cut08Result.exercise.faces.consistent ? 'ok' : 'bad']">
                {{ cut08Result.exercise.faces && cut08Result.exercise.faces.consistent ? '各面同源一致' : '存在假绿' }}
              </span>
            </p>
            <p v-if="cut08Result.exercise.path === 'jia'">
              拒写理由：<span class="mono">{{ cut08Result.exercise.reason }}</span><br/>
              正式报文：{{ cut08Result.exercise.formal_before }} → {{ cut08Result.exercise.formal_after }}
              （Δ {{ cut08Result.exercise.formal_delta }}）
            </p>
            <p v-else>
              草稿状态：{{ cut08Result.exercise.draft_state }} · 草稿时正式报文 {{ cut08Result.exercise.formal_at_draft }}<br/>
              纠正确认后正式报文：{{ cut08Result.exercise.formal_after }}（Δ {{ cut08Result.exercise.formal_delta }}）·
              直接晋升被阻：{{ cut08Result.exercise.direct_promotion_blocked ? '是' : '否' }}
            </p>
            <p v-if="cut08Result.exercise.faces" class="sub">
              校验覆盖面 {{ cut08Result.exercise.faces.coverage_face ? '绿' : '红' }} ·
              入册条数面 {{ cut08Result.exercise.faces.registry_face ? '绿' : '红' }} ·
              预览通过面 {{ cut08Result.exercise.faces.preview_face ? '绿' : '红' }}
            </p>
            <p v-if="cut08Result.exercise.reject_latency" class="sub">
              错位压测：{{ cut08Result.exercise.reject_latency.samples }} 样本 ·
              p95 {{ cut08Result.exercise.reject_latency.latency_ms.p95 }} ms
              （预算 {{ cut08Result.exercise.reject_latency.budget_ms }} ms）·
              <span :class="['tag', cut08Result.exercise.reject_latency.within_budget && cut08Result.exercise.reject_latency.no_crash ? 'ok' : 'bad']">
                {{ cut08Result.exercise.reject_latency.within_budget && cut08Result.exercise.reject_latency.no_crash ? '达标' : '超预算/崩' }}
              </span>
            </p>
          </div>
        </section>

        <section v-if="page === 'airperf' && token" class="card">
          <h2>空口时延板</h2>
          <table class="data">
            <thead><tr><th>网关</th><th>样本 ms</th><th>阈值</th><th>预算内</th></tr></thead>
            <tbody>
              <tr v-for="(a, idx) in airRows" :key="a.id">
                <td>{{ a.callsign }}</td>
                <td>{{ fmtLatency_0(a.sample_ms) }}</td>
                <td>{{ a.threshold_ms }}</td>
                <td><span :class="['tag', a.within_budget ? 'ok' : 'bad']">{{ a.within_budget ? '是' : '否' }}</span></td>
              </tr>
            </tbody>
          </table>
        </section>
      </main>
    </div>
  `,
}).mount('#app');
