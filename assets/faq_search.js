// assets/faq_search.js
/*
 * 역할: 4페이지 FAQ 검색창(영역 2)과 결과 목록을 브라우저 안에서 동작시킨다.
 *       - FAQ 제목에서 초성(ㅂㄹㄹㅋ), 완성 글자(블루링크), 조합 중인 글자(블루링ㅋ, 보즈→보증)를 찾는다.
 *       - 5개 브랜드를 한꺼번에 찾고, 결과는 파이썬이 넘긴 순서(브랜드 판매 순위 → FAQ 코드 순)로 보여준다.
 *       - 맞은 글자를 강조하고, ↑ ↓ Enter Esc와 마우스로 고른다.
 *       - 고르면 setTriggerValue("selected", FAQ 코드)로 파이썬에 알린다.
 * 누가 부르나: ui/faq_search.py가 읽어서 st.components.v2.component(js=...)로 등록한다.
 * DB가 바뀌면 고칠 곳: 없음
 *   (파이썬이 넘기는 표준 이름 faq_code, brand_name, category, sub_category, title만 쓴다)
 *
 * NOTE: 한글 비교(0~2구역)는 assets/model_search.js와 같은 코드다. 컴포넌트 JS는 다른 파일을
 *       불러올 수 없어서 복사해 두었다. 한쪽 비교 규칙을 고치면 다른 쪽도 같이 고친다.
 * NOTE: 검색은 전부 브라우저 안에서 한다. 글자를 칠 때마다 파이썬을 다시 실행하지 않으므로
 *       한글 조합(IME)이 끊기지 않는다. 파이썬으로는 '고른 FAQ 코드'만 보낸다.
 */

// ── 0. 한글 분해 도구 ──
const CHO = "ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ".split("");
const JONG = ["", ..."ㄱㄲㄳㄴㄵㄶㄷㄹㄺㄻㄼㄽㄾㄿㅀㅁㅂㅄㅅㅆㅇㅈㅊㅋㅌㅍㅎ".split("")];
// NOTE: 겹받침을 두 자음으로 나눈다. '닭'을 치는 중에는 '달'이 먼저 나오기 때문.
const SPLIT_JONG = {
  "ㄳ": "ㄱㅅ", "ㄵ": "ㄴㅈ", "ㄶ": "ㄴㅎ", "ㄺ": "ㄹㄱ", "ㄻ": "ㄹㅁ", "ㄼ": "ㄹㅂ",
  "ㄽ": "ㄹㅅ", "ㄾ": "ㄹㅌ", "ㄿ": "ㄹㅍ", "ㅀ": "ㄹㅎ", "ㅄ": "ㅂㅅ",
};
// NOTE: 띄어쓰기·기호는 무시한다. "e class", "E-Class", "eclass"가 모두 같다.
const SKIP = /[\s\-_()\/.·,?!\'"“”‘’]/;
const KEYS = ["ArrowDown", "ArrowUp", "Enter", "Escape"];
const MAX_SHOWN = 100; // NOTE: 초성 한 글자처럼 결과가 많을 때 목록에 그리는 최대 줄 수

/** 완성된 한글 한 글자인지 */
const isSyllable = (c) => c >= "가" && c <= "힣";
/** 초성 자음(ㄱ~ㅎ) 한 글자인지 */
const isCho = (c) => CHO.includes(c);

/** 한글 한 글자를 [초성 번호, 중성 번호, 종성 번호]로 나눈다. 예: '렌' → [5, 5, 4] */
function splitSyllable(c) {
  const n = c.charCodeAt(0) - 0xac00;
  return [Math.floor(n / 588), Math.floor((n % 588) / 28), n % 28];
}

/** 글자의 초성. 한글이 아니면 그 글자 그대로 */
const choOf = (c) => (isSyllable(c) ? CHO[splitSyllable(c)[0]] : c);

/** HTML 특수문자를 바꾼다. 데이터는 글자로만 넣는다(태그로 해석되지 않게). */
const escapeHtml = (s) =>
  String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

/**
 * 비교용 글자 목록을 만든다. 기호·띄어쓰기는 빼고 소문자로 바꾼다.
 * @param {string} text 원래 문자열
 * @returns {{c: string, i: number}[]} c = 비교할 글자, i = 원래 문자열에서의 위치(강조에 쓴다)
 */
function toUnits(text) {
  const out = [];
  [...text].forEach((c, i) => {
    if (!SKIP.test(c)) out.push({ c: c.toLowerCase(), i });
  });
  return out;
}

// ── 1. 한 글자 비교 ──
/**
 * 입력의 '마지막 글자'(아직 조합 중일 수 있는 글자)를 비교한다.
 *   '레' → '렌'   : 받침을 아직 안 쳤다.
 *   '쏠' → '쏘렌' : 친 받침이 사실은 다음 글자의 초성이다. (두 글자를 먹는다)
 *   '달' → '닭'   : 겹받침의 앞 자음까지만 쳤다.
 * @param {string} q 입력 글자
 * @param {string} t 비교할 글자
 * @param {string|undefined} next t 다음 글자
 * @returns {number} 맞으면 먹은 글자 수(1 또는 2), 안 맞으면 0
 */
function matchComposing(q, t, next) {
  if (!isSyllable(q) || !isSyllable(t)) return 0;
  const [qa, qb, qj] = splitSyllable(q);
  const [ta, tb, tj] = splitSyllable(t);
  if (qa !== ta || qb !== tb) return 0;
  if (qj === 0 || qj === tj) return 1;
  const qJong = JONG[qj];
  const tJong = JONG[tj];
  if (SPLIT_JONG[tJong] && SPLIT_JONG[tJong][0] === qJong) return 1;
  const qParts = SPLIT_JONG[qJong];
  if (qParts && tJong === qParts[0] && next && choOf(next) === qParts[1]) return 2;
  if (tj === 0 && next && choOf(next) === (qParts ? qParts[0] : qJong)) return 2;
  return 0;
}

// ── 2. 문자열 비교 ──
/**
 * hay의 start 위치부터 입력 q가 이어서 맞는지 본다.
 * 초성은 같은 초성의 글자와, 마지막 글자는 조합 중 규칙(matchComposing)으로 비교한다.
 * @returns {number[]|null} 맞으면 강조할 원래 위치 목록, 아니면 null
 */
function matchFrom(hay, q, start) {
  const hits = [];
  let ti = start;
  for (let k = 0; k < q.length; k += 1) {
    const t = hay[ti];
    if (!t) return null;
    const qc = q[k];
    if (qc === t.c || (isCho(qc) && choOf(t.c) === qc)) {
      hits.push(t.i);
      ti += 1;
      continue;
    }
    const isLast = k === q.length - 1;
    const eaten = isLast ? matchComposing(qc, t.c, hay[ti + 1] && hay[ti + 1].c) : 0;
    if (!eaten) return null;
    for (let s = 0; s < eaten; s += 1) hits.push(hay[ti + s].i);
    ti += eaten;
  }
  return hits;
}

/**
 * 영어 '초성' = 단어 첫 글자로 찾는다. 예: "my" → "Model Y"
 * @returns {number[]|null} 맞으면 강조할 위치(각 단어 첫 글자), 아니면 null
 */
function matchInitials(text, q) {
  if (!/^[a-z0-9]+$/.test(q)) return null;
  const heads = [];
  const re = /[A-Za-z0-9]+/g;
  let m;
  while ((m = re.exec(text))) heads.push({ c: m[0][0].toLowerCase(), i: m.index });
  for (let s = 0; s + q.length <= heads.length; s += 1) {
    const part = heads.slice(s, s + q.length);
    if (part.every((h, k) => h.c === q[k])) return part.map((h) => h.i);
  }
  return null;
}

/**
 * FAQ 한 개를 찾는다. 제목 안 어디서든 이어서 맞으면 찾은 것이다.
 * @param {{text: string, hay: {c: string, i: number}[]}} item 미리 만든 검색 항목
 * @param {string[]} q 입력 글자 목록
 * @returns {Set<number>|null} 강조할 위치 묶음, 못 찾으면 null
 */
function matchItem(item, q) {
  for (let s = 0; s < item.hay.length; s += 1) {
    const hits = matchFrom(item.hay, q, s);
    if (hits) return new Set(hits);
  }
  const initials = matchInitials(item.text, q.join(""));
  return initials ? new Set(initials) : null;
}

// ── 3. 목록 한 줄 HTML ──
/** 맞은 글자를 <mark>로 감싼다. offset = 한 줄 문자열에서 이 부분이 시작하는 위치 */
function highlight(text, hits, offset) {
  return [...text]
    .map((c, i) => (hits.has(i + offset) ? `<mark>${escapeHtml(c)}</mark>` : escapeHtml(c)))
    .join("")
    .replace(/<\/mark><mark>/g, "");
}

/** 오른쪽 보조 글자: "대분류 > 소분류". 같은 제목이 여러 카테고리에 있을 때 가려 보게 한다. */
function metaText(f) {
  return [f.category, f.sub_category].filter(Boolean).join(" > ");
}

/** 결과 한 줄(li) HTML: 브랜드 | 제목(강조) | 카테고리 */
function optionHtml(result, k, active) {
  const f = result.item.faq;
  return (
    `<li class="fs-option" role="option" id="fs-opt-${k}" data-k="${k}" aria-selected="${k === active}">` +
    `<span class="fs-brand">${escapeHtml(f.brand_name)}</span>` +
    `<span class="fs-title">${highlight(f.title, result.hits, 0)}</span>` +
    `<span class="fs-meta">${escapeHtml(metaText(f))}</span></li>`
  );
}

// ── 4. 컴포넌트 본체 ──
/** 파이썬이 넘긴 FAQ 목록으로 검색 항목(제목 + 비교용 글자)을 미리 만든다. */
function buildIndex(faqs) {
  return (faqs || []).map((faq) => ({ faq, text: faq.title, hay: toUnits(faq.title) }));
}

/** 화면 요소와 상태를 한 번만 만든다. (파이썬이 다시 실행돼도 같은 DOM을 쓴다) */
function createState(root) {
  return {
    root,
    wrap: root.querySelector(".fs"),
    input: root.querySelector(".fs-input"),
    list: root.querySelector(".fs-list"),
    count: root.querySelector(".fs-count"),
    index: [],
    results: [],
    active: -1,
    composing: false, // 한글 조합 중인지
    queuedKey: null, // 조합 중에 누른 방향키·Enter (조합이 끝나면 실행)
    lastEnter: 0, // Enter 두 번 실행 방지용 시각
    send: () => {},
  };
}

/** 검색어로 결과를 다시 계산하고 목록을 그린다. 입력값(input.value)은 절대 바꾸지 않는다. */
function renderResults(st) {
  const raw = st.input.value;
  st.wrap.classList.toggle("fs--has", raw.length > 0);
  const q = toUnits(raw).map((u) => u.c);
  if (!q.length) return closeList(st);
  // NOTE: 파이썬이 이미 '브랜드 판매 순위 → FAQ 코드' 순서로 넘기므로 찾은 순서가 곧 보여줄 순서다.
  const found = st.index.map((item) => ({ item, hits: matchItem(item, q) })).filter((r) => r.hits);
  st.results = found.slice(0, MAX_SHOWN);
  st.active = st.results.length ? 0 : -1;
  const more = found.length > MAX_SHOWN ? ` · 앞 ${MAX_SHOWN}개만 표시` : "";
  st.count.textContent = found.length ? `검색 결과 ${found.length}개 · 브랜드 판매 순위 → FAQ 코드 순${more}` : "";
  st.list.innerHTML = st.results.length
    ? st.results.map((r, k) => optionHtml(r, k, st.active)).join("")
    : `<li class="fs-empty">‘${escapeHtml(raw.trim())}’와 맞는 FAQ가 없습니다</li>`;
  st.wrap.classList.add("fs--open");
  st.input.setAttribute("aria-expanded", "true");
  setActive(st, st.active);
}

/** k번째 줄을 고른 상태로 칠하고, 보이도록 목록을 스크롤한다. */
function setActive(st, k) {
  st.active = k;
  st.list.querySelectorAll(".fs-option").forEach((el) => el.setAttribute("aria-selected", String(Number(el.dataset.k) === k)));
  const el = st.list.querySelector(`#fs-opt-${k}`);
  if (!el) return st.input.removeAttribute("aria-activedescendant");
  st.input.setAttribute("aria-activedescendant", el.id);
  // NOTE: 페이지 전체가 아니라 목록 안에서만 스크롤한다.
  const top = el.offsetTop - st.list.offsetTop;
  if (top < st.list.scrollTop) st.list.scrollTop = top;
  else if (top + el.offsetHeight > st.list.scrollTop + st.list.clientHeight) st.list.scrollTop = top + el.offsetHeight - st.list.clientHeight;
}

/** 결과 목록을 닫는다. */
function closeList(st) {
  st.wrap.classList.remove("fs--open");
  st.input.setAttribute("aria-expanded", "false");
  st.input.removeAttribute("aria-activedescendant");
}

/** k번째 결과를 고른다 → 파이썬에 FAQ 코드를 보내고 검색창을 비운다. */
function choose(st, k) {
  const r = st.results[k];
  if (!r) return;
  st.input.value = "";
  st.wrap.classList.remove("fs--has");
  closeList(st);
  st.send(r.item.faq.faq_code);
}

/** 방향키·Enter 동작을 실행한다. */
function runKey(st, key) {
  const n = st.results.length;
  if (key === "Enter") {
    // NOTE: 브라우저에 따라 조합을 끝내는 Enter가 한 번 더 들어온다. 짧은 시간 안의 두 번째는 무시한다.
    if (Date.now() - st.lastEnter < 80) return;
    st.lastEnter = Date.now();
    choose(st, st.active);
  } else if (n && key === "ArrowDown") setActive(st, (st.active + 1) % n);
  else if (n && key === "ArrowUp") setActive(st, (st.active - 1 + n) % n);
}

/**
 * 누른 키가 우리가 쓰는 키(↑ ↓ Enter Esc)인지 알아낸다.
 * NOTE: 윈도우 크롬은 한글 조합 중에 누른 키를 key='Process'로 준다. 그때는 물리 키(code)로 알아낸다.
 * @returns {string|null} "ArrowDown" | "ArrowUp" | "Enter" | "Escape" | null
 */
function keyName(e) {
  if (KEYS.includes(e.key)) return e.key;
  if (e.code === "NumpadEnter") return "Enter";
  return KEYS.includes(e.code) ? e.code : null;
}

/** 키보드 처리. 조합 중에 누른 키는 기억했다가 조합이 끝난 뒤 한 번만 실행한다. */
function onKeyDown(st, e) {
  const key = keyName(e);
  if (!key) return; // 일반 글자는 브라우저·IME에 그대로 맡긴다.
  if (key === "Escape") return closeList(st);
  if (!st.wrap.classList.contains("fs--open")) {
    if (key === "ArrowDown" && st.input.value.trim()) renderResults(st);
    return;
  }
  if (e.isComposing || st.composing || e.keyCode === 229) {
    // NOTE: 조합 중에는 기본 동작을 막지 않는다. 막으면 IME가 글자를 확정하지 못할 수 있다.
    st.queuedKey = key;
    return;
  }
  e.preventDefault(); // 커서가 맨 앞·맨 뒤로 튀지 않게
  runKey(st, key);
}

/** 입력창·목록에 이벤트를 한 번만 붙인다. */
function bindEvents(st) {
  const { input, list } = st;
  // NOTE: 조합 중에도 input 이벤트가 온다. 목록만 다시 그리고 입력값은 건드리지 않아 IME가 끊기지 않는다.
  input.addEventListener("input", () => renderResults(st));
  input.addEventListener("compositionstart", () => { st.composing = true; });
  input.addEventListener("compositionend", () => {
    st.composing = false;
    requestAnimationFrame(() => {
      renderResults(st);
      const key = st.queuedKey;
      st.queuedKey = null;
      if (key) runKey(st, key);
    });
  });
  input.addEventListener("keydown", (e) => onKeyDown(st, e));
  input.addEventListener("focus", () => { if (input.value.trim()) renderResults(st); });
  // NOTE: 목록을 누르는 순간 blur가 먼저 와서 목록이 닫히지 않게 조금 늦게 닫는다.
  input.addEventListener("blur", () => setTimeout(() => closeList(st), 120));
  list.addEventListener("mousemove", (e) => {
    const el = e.target.closest(".fs-option");
    if (el && Number(el.dataset.k) !== st.active) setActive(st, Number(el.dataset.k));
  });
  list.addEventListener("mousedown", (e) => {
    const el = e.target.closest(".fs-option");
    if (!el) return;
    e.preventDefault(); // 입력창 포커스 유지
    choose(st, Number(el.dataset.k));
  });
  st.root.querySelector(".fs-clear").addEventListener("click", () => {
    input.value = "";
    st.wrap.classList.remove("fs--has");
    closeList(st);
    input.focus();
  });
}

/**
 * Streamlit이 부르는 진입점. 처음 그릴 때와, 파이썬이 넘기는 data가 바뀔 때마다 불린다.
 * @param {object} component Streamlit이 넘기는 객체 { data, parentElement, setTriggerValue }
 *   data = { faqs: [...], placeholder: "..." }
 */
export default function (component) {
  const { data, parentElement, setTriggerValue } = component;
  // NOTE: 이 함수는 여러 번 불리지만 DOM은 그대로 남는다. 상태를 DOM에 붙여 두고 한 번만 초기화한다.
  const holder = parentElement.querySelector(".fs");
  if (!holder.__fsState) {
    holder.__fsState = createState(parentElement);
    bindEvents(holder.__fsState);
  }
  const st = holder.__fsState;
  st.index = buildIndex(data && data.faqs);
  st.send = (code) => setTriggerValue("selected", code);
  st.input.placeholder = (data && data.placeholder) || "";
  if (st.wrap.classList.contains("fs--open")) renderResults(st);
}
