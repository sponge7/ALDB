// 장비 상세 창 (ship.html, gear.html 공용). data-gear="<장비 id>" 가 있는 .gear 를 누르면 열림
(()=>{
const gd = document.createElement('dialog');
gd.id = 'gd'; gd.setAttribute('aria-label','장비 상세');
document.body.append(gd);
// 장비 데이터(약 200KB)는 처음 누를 때 한 번만 읽음
let gearsLoading, backing = null;
// 상세 설명의 자동 문구. 장비 자료(gears.js)의 note에는 아래 번호만 들어 있음 → 문구는 여기서만 고치면 됨
const NOTE_TEXT = {
  intercept: '적 공습 시 요격용 전투기가 출격합니다.',
  nointercept: '적 공습 시 요격하지 않고 적 함선 공격만 합니다.',
  torp_focus: '집속형입니다. 어뢰를 적에게 조준해 한곳으로 모아 떨어뜨립니다.',
  homing: '유도 어뢰입니다. 가까운 적을 향해 방향을 틀며 따라갑니다.',
  torp_parallel: '평행형입니다. 어뢰를 앞으로 나란히 떨어뜨려 넓게 퍼집니다.',
};
const script = (src, name) => window[name] ? Promise.resolve(window[name]) : new Promise((ok,fail)=>{
  const js = document.createElement('script');
  js.src = src;
  js.onload = ()=>ok(window[name]);
  js.onerror = ()=>{ js.remove(); fail(); };
  document.body.append(js);
});
const loadGears = () => gearsLoading ??= script('data/gears.js','GEARS').catch(e=>{ gearsLoading = null; throw e; });
// 직접 쓴 상세 설명(data/gear_notes.js): 못 읽어도 창은 열림
let notesLoading;
const loadNotes = () => notesLoading ??= script('data/gear_notes.js','GEAR_NOTES').catch(()=>({}));
// 함선 페이지에서 연 경우 그 칸이 1번(주포)인지 아닌지에 맞는 설명. 장비도감에서는 주로 쓰는 용도
const tipsFor = (g, slot) => {
  const want = slot===undefined ? null : slot==='0' ? 'm' : 's';
  return !want || !g.alt || (g.tr||'m')===want ? g.tip : g.alt[want] || g.tip;
};
async function openGear(id, slot){
  let g;
  try{ g = (await loadGears())[id]; }catch{}
  const own = (await loadNotes())?.[id] || '';
  await backing;
  if(gd.open) return;
  gd.innerHTML = `<div class="gd">
    <div class="gd-head"><img src="img/gears/${encodeURIComponent(id)}.png" alt="">
      <div><h2>${g ? g.ko||g.en : ''}</h2>${g?.ko&&g.en?`<p>${g.en}</p>`:''}${g?`<p>${'★'.repeat(g.star)} · ${g.type} · ${g.nation}</p>`:''}</div>
      <button class="gd-close" aria-label="닫기">✕</button></div>
    ${!g ? '<p class="none">장비 정보를 불러오지 못했어요.</p>' : `
    <h3>얻는 방법</h3>${g.get.length ? `<ul>${g.get.map(x=>`<li>${x}</li>`).join('')}</ul>` : '<p class="none">획득처 정보 없음</p>'}
    <h3>스펙 <small>강화 전 → +${g.lv}강</small></h3><table>${g.stats.map(([k,v])=>`<tr><th>${k}</th><td>${v}</td></tr>`).join('')}</table>
    ${g.stats.some(([k])=>k==='표기 DPS') ? '<p class="none">표기 DPS = 총 대미지 × 보정 ÷ 간격. 전부 명중한다고 보고, 함선 스탯·스킬은 넣지 않은 비교용 숫자입니다.</p>' : ''}
    ${g.fx.length ? `<h3>장비 효과</h3>${g.fx.map(f=>`<p class="fx"><b>${f.name}</b>\n${f.desc}</p>`).join('')}` : ''}
    <section class="gd-note"><h3>상세 설명</h3>${(g.note||[]).filter(k=>NOTE_TEXT[k]).map(k=>`<p>${NOTE_TEXT[k]}</p>`).join('')}
      ${(g.sum||[]).map(x=>`<p>${x}</p>`).join('')}
      ${tipsFor(g,slot) ? `<ul>${tipsFor(g,slot).map(x=>`<li>${x}</li>`).join('')}</ul>` : ''}<div class="own"></div></section>`}
  </div>`;
  // 직접 쓴 글은 태그로 해석하지 않고 글자 그대로 넣음
  const box = gd.querySelector('.gd-note .own');
  if(box) box.textContent = own;
  // 쓸 내용이 없으면 상자째 숨김 (안 쓰이는 낮은 등급 장비 등)
  const note = gd.querySelector('.gd-note');
  if(note && !note.querySelector('p,li') && !own) note.remove();
  gd.showModal();
  gd.scrollTop = 0;
  // 폰의 뒤로 가기로 페이지를 떠나지 않고 창만 닫히게 함
  history.pushState({gear:1},'');
}
document.addEventListener('click',e=>{ const r=e.target.closest('.gear'); if(r) openGear(r.dataset.gear, r.dataset.slot); });
document.addEventListener('keydown',e=>{
  const r=e.target.closest('.gear');
  if(r && (e.key==='Enter'||e.key===' ')){ e.preventDefault(); openGear(r.dataset.gear, r.dataset.slot); }
});
gd.addEventListener('click',e=>{ if(e.target===gd || e.target.closest('.gd-close')) gd.close(); });
// ✕로 닫으면 위에서 넣은 기록을 되돌림. 되돌리기는 바로 끝나지 않아서, 끝날 때까지 새 창을 기다리게 함(backing)
gd.addEventListener('close',()=>{
  if(history.state?.gear) backing = new Promise(done=>{
    addEventListener('popstate',()=>{ backing = null; done(); },{once:true});
    history.back();
  });
});
addEventListener('popstate',()=>{ if(gd.open && !history.state?.gear) gd.close(); });
})();
