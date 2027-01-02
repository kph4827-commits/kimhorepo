"use strict";
const $ = id => document.getElementById(id);
const fragment = location.hash.slice(1);
if (/^[A-Za-z0-9_-]{40,80}$/.test(fragment)) {
  sessionStorage.setItem("kimho-session", fragment);
  history.replaceState(null, "", location.pathname);
}
const token = sessionStorage.getItem("kimho-session") || "";
let state = null, mode = "auto", activePage = "chat", inFlight = "", pollBusy = false, videoUrl = null;
let localAction = false, stopped = false;
const rendered = new Map();
let currentTab="";
const drafts=new Map();
function selectTab(key){
  drafts.set(currentTab,$("prompt").value);
  currentTab=key;
  $("prompt").value=drafts.get(key)||"";
  $("prompt").dispatchEvent(new Event("input"));
  goPage("chat");draw(state);$("prompt").focus();
}
function displayChat(s){
  const t=s.tabs[currentTab];
  if(t)return {...s,...t,busy:!!t.pending};
  return s.active_tab?{...s,busy:false,pending:null}:s;
}
function showTabs(s){
  if(currentTab&&!s.tabs[currentTab])currentTab="";
  const list=[["","기본 · 개발"],...Object.entries(s.tabs).map(([k,t],i)=>[k,(t.history[0]?.content||"대화 "+(i+2)).slice(0,14)+(t.pending?t.active?" · 실행":" · 대기":t.error?" · 실패":"")])];
  if(changed("tabs",[list,currentTab])){
    $("chat-tabs").replaceChildren();
    for(const [key,title] of list){
      const b=node("button",title,key===currentTab?"primary":"outline");
      b.onclick=()=>selectTab(key);$("chat-tabs").append(b);
    }
    setText("close-tab",currentTab?"탭 닫기":"대화 비우기");
    setText("composer-help",currentTab?"독립 로컬 대화 · 메모리가 충분하면 두 탭이 동시에 답변합니다. 개발 명령은 기본 탭에서 입력하세요.":"Enter 전송 · Shift+Enter 줄바꿈 · 명령어 미리보기 가능");
    for(const el of document.querySelectorAll(".mode-row [data-mode],#commands-open,#preview-command"))el.hidden=!!currentTab;
  }
}
const titles = {dashboard:"대시보드",chat:"AI 대화", develop:"기능개선 · GitHub",pair:"S24 연결",video:"영상 제작",settings:"상태 · 설정"};
function node(tag, text, cls) {
  const el = document.createElement(tag);
  if (text !== undefined) el.textContent = text;
  if (cls) el.className = cls;
  return el;
}
function setText(id,text){$(id).textContent=String(text ?? "");}
function hide(id, yes){$(id).classList.toggle("hidden",yes);}
function error(text){setText("global-error",text);hide("global-error",!text);}
async function fetchJSON(path,body) {
  const headers = {Authorization:"Bearer "+token};
  const options = {headers,cache:"no-store",credentials:"omit",redirect:"error"};
  if (body) {options.method="POST";headers["Content-Type"]="application/json";options.body=JSON.stringify(body);}
  const response=await fetch(path,options);
  const data=await response.json();
  return {response,data};
}
async function action(body) {
  if (localAction) return false;
  localAction=true;error("");updateControls();
  try {
    for(let i=0;i<3;i++){
      const {response,data}=await fetchJSON("/api/action",body);
      if(response.ok){
        if(pollBusy)while(pollBusy)await new Promise(resolve=>setTimeout(resolve,20));
        await refresh();return true;
      }
      if(data.consent==="bundle"){
        if(!window.confirm(data.error))return false;
        body={action:"publish-all",token:data.token,confirmed:true,from_chat:true};
        continue;
      }
      if(data.consent==="public" || data.consent==="download"){
        if(!window.confirm(data.error))return false;
        if(data.consent==="public")body.consent=true;else body.download=true;
      }else{error(data.error || "요청하지 못했습니다.");return false;}
    }
    error("승인 처리에 실패했습니다.");return false;
  }catch(e){error("로컬 프로그램에 연결할 수 없습니다. Kimho AI 실행 창을 확인하세요.");return false;}
  finally{localAction=false;updateControls();}
}
function goPage(page){
  if(!titles[page])return;
  activePage=page;setText("page-title",titles[page]);
  document.querySelectorAll(".page").forEach(x=>x.classList.toggle("active",x.id==="page-"+page));
  document.querySelectorAll(".nav").forEach(x=>x.classList.toggle("active",x.dataset.page===page));
  $("sidebar").classList.remove("open");
  if(page==="chat")$("prompt").focus();
}
function setMode(next){
  mode=next;
  document.querySelectorAll(".mode").forEach(b=>b.classList.toggle("selected",b.dataset.mode===mode));
  const text={auto:"메시지를 입력하세요…",chat:"AI에게 질문하세요…",web:"공개 자료에서 찾을 검색어를 입력하세요…",develop:"개선할 기능을 구체적으로 입력하세요…"};
  $("prompt").placeholder=text[mode];
  $("preview-command").hidden=mode==="web"||mode==="develop";
  setText("composer-help",mode==="web"?"공개 웹 API에 검색어만 전송합니다. 출처를 함께 표시합니다.":mode==="develop"?"기능개선 설정에 따라 로컬 자동 저장 또는 검토 후 저장 · GitHub 전송은 공유 설정에 따름": "첫 메시지를 보내면 필요한 무료 AI 모델을 준비합니다. Enter 전송 · Shift+Enter 줄바꿈");
}
function updateControls(){
  const busy=!state || state.busy || localAction;
  $("direct-send").disabled=busy||!state?.bundle?.files.length;
  $("stop-work").disabled=!state||localAction||state.stopping||!(state.busy||state.warming||state.side_tab||state.videos.some(v=>["queued","running"].includes(v.state)));
  $("merge-check").disabled=busy||!state?.outbox.length;
  $("publish-compatible").disabled=busy||!state?.bundle?.files.length;
  $("publish-all").disabled=busy||!state?.bundle?.files.length;
  $("backup-all").disabled=busy||!state?.outbox.length;
  $("bulk-plan").disabled=busy;$("goal-file").disabled=busy;
  $("preview-command").disabled=busy||!$("prompt").value.trim()||$("prompt").value.trim().length>996;
  const running=state?.batch_active&&state?.busy;
  if(state)drawDashboard(state);
  $("commands-open").disabled=!state||localAction;
  $("send").disabled=(busy&&!running)||localAction||!$("prompt").value.trim();
  $("send").textContent=running?"명령 전송":state?.busy?"처리 중…":"보내기 ↑";
  $("start-ai").disabled=busy || !!state?.engine;
  $("start-ai").textContent=state?.engine?"AI 준비 완료":"AI 준비";
  ["failed-goals","batch-preset","local-check","login","local-save","new-chat","save-chat","develop-send","github-connect","github-status","refresh-source","pair-connect","pair-stop","diagnose","update","quit","approve","discard"].forEach(id=>$(id).disabled=busy);
  $("new-chat").disabled=!state||localAction;
  const t=state?.tabs?.[currentTab];
  $("close-tab").disabled=t?!!t.pending:busy;
  if(t){
    $("send").disabled=localAction||!!t.pending||!$("prompt").value.trim();
    $("send").textContent=t.pending?(t.active?"답변 중":"대기 중"):busy?"대기열에 추가":"보내기 ↑";
    $("save-chat").disabled=!!t.pending||!t.history.length;
  }
  document.querySelectorAll(".video-create,#caption-video").forEach(b=>b.disabled=localAction||!!state?.videos.some(v=>["queued","running"].includes(v.state)));
}
function inlineStatus(s){
  const raw=String(s.status||"준비 중").trim();
  const match=raw.match(/^(\d+)\/(\d+) · (.+)$/);
  const stage=match?match[3]:raw;
  const prefix=match&&!s.batch_active?match[2]+"건 중 "+match[1]+"번째 · ":
    s.batch_active&&s.remaining?.length?(s.completed+s.remaining.length)+"건 중 "+(s.completed+1)+"번째 · ":"";
  const label=stage.replace("공식 문서 및 공개 웹 조사 중","웹 자료 조사 중")
    .replace("관련 라이브러리 선택 및 공식 API 문서 조회 중","공식 문서 확인 중")
    .replace("GitHub 수신 또는 로컬 소스 준비 중","소스 준비 중")
    .replace("로컬 AI 코드 생성 및 검사","코드 작성·검사")
    .replace("로컬 AI가 답변을 생성 중","답변 작성 중")
    .replace("소스 검사 통과 · 내 PC에 저장 중","검사 통과 · 저장 중")
    .replace(/…+$/,"");
  const pct=Number.isFinite(s.progress)&&!match&&stage.includes("MB")?" · "+s.progress+"%":"";
  return prefix+label+pct+(s.paused?" · 중지 요청됨":"");
}
function progressMessage(){
  const box=node("article",undefined,"message assistant pending");
  const line=node("div",undefined,"inline-progress");
  line.setAttribute("role","status");line.setAttribute("aria-live","polite");line.setAttribute("aria-atomic","true");
  const text=node("span","준비 중");text.id="live-step";line.append(text);box.append(line);
  return box;
}
function collapsedText(box,label,content){
  const details=node("details",undefined,"message-details");
  details.append(node("summary",label),node("div",content,"detail-text"));box.append(details);
}
function message(role,text,cls="",question=""){
  const box=node("article",undefined,"message "+(role==="user"?"user":"assistant")+" "+cls);
  const report=role==="assistant"&&!cls&&text.startsWith("기능개선 실행 결과 · ");
  const longList=role==="user"&&(text.length>760||text.split("\n").length>5);
  const first=report?text.split("\n")[0].replace("기능개선 실행 결과 · ","기능개선 · "):longList?text.split("\n")[0].slice(0,90)+" …":text;
  box.append(node("div",role==="user"?"나":cls==="error"?"시스템 오류":"Kimho AI","message-name"),node("div",first,"message-body"));
  if(report){
    const notice=text.split("\n").filter(x=>/^(GitHub |내장 |누적 처리|자체 기능개선 |실패한 목표|남은 목표|이번 작업만|응답 규칙은)/.test(x));
    if(notice.length)box.append(node("div",notice.join(" · "),"small"));
    collapsedText(box,"항목별 결과 보기",text.slice(text.indexOf("\n")+1).trim());
    const open=node("button","기능개선 열기","mode");open.onclick=()=>goPage("develop");box.append(open);
  }else if(longList)collapsedText(box,"입력 전체 보기",text);
  if(role==="assistant"&&!cls&&!report){
    const row=node("div",undefined,"mode-row");
    const copy=node("button","복사","mode");
    copy.onclick=async()=>{try{await navigator.clipboard.writeText(text);copy.textContent="복사 완료";}catch{error("복사 권한을 확인하세요.");}};
    row.append(copy);
    if(question){
      const revise=node("button","질문 수정","mode");
      revise.onclick=()=>{
        if(state?.busy||($("prompt").value.trim()&&!confirm("현재 입력한 내용을 이전 질문으로 교체할까요?")))return;
        setMode("chat");$("prompt").value=question;$("prompt").dispatchEvent(new Event("input"));$("prompt").focus();
      };
      row.append(revise);
    }
    for(const [title,extra] of [["더 자세히","구체적인 예시와 방법을 포함해 더 자세히 설명해 줘."],["핵심 요약","핵심을 세 문장으로 요약해 줘."]]){
      const btn=node("button",title,"mode");btn.onclick=()=>{if(state?.busy||($("prompt").value.trim()&&!confirm("입력 중인 내용을 교체할까요?")))return;setMode("chat");$("prompt").value="다음 답변을 바탕으로 "+extra+"\n"+(text.length>850?text.slice(0,420)+"\n…\n"+text.slice(-420):text);$("prompt").dispatchEvent(new Event("input"));$("prompt").focus();};row.append(btn);
    }
    box.append(row);
  }
  return box;
}
function changed(key,value){
  const serial=JSON.stringify(value);
  if(rendered.get(key)===serial)return false;
  rendered.set(key,serial);return true;
}
function allowedLink(value){
  try {
    const u=new URL(value);
    const hosts=["github.com","en.wikipedia.org","ko.wikipedia.org","docs.python.org","numpy.org","docs.opencv.org","pillow.readthedocs.io"];
    return u.protocol==="https:"&&!u.username&&!u.password&&hosts.includes(u.hostname)?u.href:null;
  }catch{return null;}
}
let resultFilter="total";
function filterResults(filter){
  resultFilter=filter;
  for(const b of document.querySelectorAll(".metrics button"))b.setAttribute("aria-pressed",String(b.dataset.filter===filter));
  if(state)drawDashboard(state);
}
for(const b of document.querySelectorAll(".metrics button"))b.onclick=()=>filterResults(b.dataset.filter);
$("dash-find").oninput=()=>filterResults(resultFilter);
$("dash-reset").onclick=()=>{$("dash-find").value="";filterResults("total");};
$("dash-retry").onclick=()=>action({action:"chat",prompt:"실패만 재시도",mode:"auto"});
$("dash-offline").onchange=()=>{
  $("offline").checked=$("dash-offline").checked;
  $("offline").dispatchEvent(new Event("change"));
  if(state)drawDashboard(state);
};
$("dash-refresh-git").onclick=async()=>{
  if(await action({action:"chat",mode:"auto",prompt:"GitHub 상태",offline:$("offline").checked}))goPage("chat");
};
$("dash-push").onclick=()=>action({action:"chat",mode:"auto",prompt:"전체 병합 후 푸시",offline:$("offline").checked});
$("dash-optimize").onclick=()=>action({action:"chat",prompt:"자체개선 최적화",mode:"auto"});
function drawDashboard(s){
  const running=Number(s.batch_active && s.remaining.length>0);
  const completed=Math.max(s.completed,s.failed_goals.length);
  const total=completed+s.remaining.length;
  setText("dash-total",total);
  setText("dash-ok",completed-s.failed_goals.length);
  setText("dash-fail",s.failed_goals.length);
  setText("dash-wait",s.remaining.length-running);
  const pending=s.remaining.length>0;
  setText("dash-summary",running?"진행 중 · "+s.remaining[0]:pending?"일시정지 · "+s.remaining[0]:total?"최근 작업 묶음 · 처리 "+completed+"건":"시작할 작업을 선택하세요");
  setText("dash-git","GitHub · 업로드 대기 "+s.outbox.length+"건");
  setText("dash-go",running?(s.paused?"멈춤 요청됨":"일시정지"):pending?"이어서 실행":"실행 시작");
  $("dash-go").disabled=!!(s.paused||localAction||(s.busy&&!running)||(!running&&s.preview&&!s.auto_develop));
  $("dash-select").disabled=s.busy||pending;
  $("dash-preview").disabled=s.busy||pending;
  const local=pending?s.batch_offline:$("offline").checked;
  $("dash-offline").checked=local;
  $("dash-offline").disabled=s.busy||pending;
  setText("dash-source",s.catalog?.sha?"소스 "+s.catalog.sha.slice(0,12):"소스 연결 대기");
  setText("dash-sync-mode",s.auto_sync?"자동 전송 켜짐":"수동 전송");
  setText("dash-sync-status",s.team);
  $("dash-refresh-git").disabled=localAction||s.busy||local;
  $("dash-push").disabled=localAction||s.busy||local||!s.bundle.files.length;
  setText("dash-saved",s.batch_warning||"최근 작업 결과는 이 PC에 저장됩니다.");
  setText("dash-mode",[local?"로컬 전용":"온라인 조사",s.auto_develop?"자동 저장":"검토 후 저장",!local&&s.auto_develop&&s.auto_sync?"GitHub 자동 전송":"자동 전송 안 함"].join(" · "));
  setText("dash-engine",s.warming?"AI 준비 중":s.engine?"AI 연결됨":s.keep_hot?"AI 자동 준비 켜짐":"AI 대기");
  setText("dash-stats",s.sample_summary);
  const ready=s.auto_develop&&s.automatic_repair&&s.keep_hot&&s.direct_answers;
  $("dash-optimize").disabled=ready||localAction||s.busy||!!s.preview;
  setText("dash-optimize",ready?"최적화 설정 적용됨":"자체개선 최적화");
  $("dash-retry").disabled=localAction||s.busy||pending||!s.failed_goals.length||!!s.preview;
  const query=$("dash-find").value.trim().toLowerCase();
  if(!changed("dash-log",[s.run_rows,s.remaining,s.failed_goals,running,query,resultFilter]))return;
  const rows=$("dash-rows");
  rows.replaceChildren();
  const add=(task,file,status,note,time)=>{
    const group=status==="실패"?"fail":status==="대기"?"wait":status==="진행 중"?"active":"ok";
    if(resultFilter!=="total"&&group!==resultFilter)return;
    if(query&&![task,file,status,note].join(" ").toLowerCase().includes(query))return;
    const row=node("tr"),label=node("td",task);
    if(file)label.append(node("small",file));
    const chip=node("td");
    chip.append(node("span",status,status==="실패"?"failed":status==="진행 중"?"current":""));
    row.append(label,chip,node("td",note),node("td",time));
    rows.append(row);
  };
  s.remaining.forEach((task,i)=>add(task,"",i<running?"진행 중":"대기",i<running?"처리 중":"순서 "+(completed+i+1),"—"));
  for(const r of [...s.run_rows].reverse())add(r.task,r.file,r.status,r.note,r.time);
  for(const task of s.failed_goals)if(!s.run_rows.some(r=>r.task===task&&r.status==="실패"))add(task,"","실패","이전 기록에 원인과 시각이 없습니다. 실패만 재시도로 현재 소스를 확인하세요.","—");
  setText("dash-empty",query||resultFilter!=="total"?"조건에 맞는 작업이 없습니다.":"실행할 작업을 선택하면 여기에 결과가 표시됩니다.");
  hide("dash-empty",rows.childElementCount>0);
}
$("dash-chat").onclick=()=>goPage("chat");
$("dash-git").onclick=()=>{goPage("develop");$("queue").scrollIntoView({block:"center"});};
$("dash-preview").onclick=async()=>{
  if(await action({action:"chat",mode:"auto",prompt:"/인식 "+$("dash-select").value,offline:true}))goPage("chat");
};
$("dash-go").onclick=async()=>{
  if(!state||localAction)return;
  const prompt=state.batch_active?"연속개선 멈춰":state.remaining.length?"연속개선 재개":$("dash-select").value;
  await action({action:"chat",mode:"auto",prompt,offline:$("offline").checked});
};
function draw(s){
  state=s;showTabs(s);
  setText("live-count","실행 창 "+(s.peers.length+1)+" · AI "+s.slots+"슬롯");
  setText("peer-stats","같은 PC의 다른 창 "+s.peers.length+"개 · 작업 중 "+s.peers.filter(p=>p.busy).length+"개 · 임시 파일 정리 "+s.cleaned+"개");
  setText("stop-work",s.stopping?"중지 중…":"작업 중지");
  drawDashboard(s);
  $("watch-source").checked=s.watch;setText("read-notice",s.reading?"확인 중…":s.read_notice);
  setText("jump-queue","대기 "+s.outbox.length);
  setText("jump-review","검토 "+(s.waiting+Number(Boolean(s.preview))));
  if(changed("catalog",[s.catalog,s.targets]))drawCatalog(s);
  $("auto-sync").checked=s.auto_sync;$("auto-sync").disabled=s.busy;
  $("auto-launch").checked=s.auto_launch;$("auto-launch").disabled=s.busy||!s.auto_sync;
  setText("team-status",s.team);
  $("self-run").disabled=s.busy||s.remaining.length>0||!!s.preview;
  setText("self-note",(s.auto_develop?"자동 저장 켜짐":"검토 후 저장")+" · "+(s.auto_sync?"GitHub 자동 전송 켜짐":"GitHub 자동 전송 꺼짐")+" · 답변, 채팅 인식, 엔진 점검 3건을 모델 없이 실행합니다.");
  $("auto-develop").checked=s.auto_develop;$("auto-develop").disabled=s.busy;
  hide("outbox-link",!s.outbox.length);
  setText("outbox-link","업로드 대기 "+s.outbox.length+"건 보기");
  $("keep-hot").checked=s.keep_hot;
  setText("health-note",(s.keep_hot?s.health_note:"자동 점검 꺼짐")+" · 복구 "+s.restarts+"회 · "+s.sample_summary);
  $("automatic-repair").checked=s.automatic_repair||s.repair;
  $("automatic-repair").disabled=s.busy||!s.auto_develop||s.repair;
  setText("mode-summary",(s.auto_develop?"자동 개발":"검토 후 저장")+" · "+(s.auto_sync?"GitHub 자동 전송":"PC 저장"));
  $("repair").checked=s.repair;$("repair").disabled=s.busy;
  const cap=s.capacity, gb=n=>n==null?"확인 불가":(n/2**30).toFixed(1)+" GiB";
  setText("ram-info","여유 RAM "+gb(cap.large.ram)+" · 여유 디스크 "+gb(cap.large.disk));
  setText("model-info",["large","max"].map(k=>(k==="large"?"8B":"32B")+" · 필요 여유 RAM "+gb(cap[k].minimum)+(cap[k].fits?" · 선택 가능":" · 여유 공간 확인 필요")).join(" / "));
  $("profile").value=s.profile;$("profile").disabled=s.busy;
  const remaining=s.remaining||[], failed=s.failed_goals||[];
  const active=s.batch_active&&remaining.length>0;
  hide("flow-bar",!(remaining.length||failed.length));
  setText("flow-note",(active?(s.paused?"멈춤 요청":"실행 중"):remaining.length?"일시정지":"개선 종료")+" · 처리 "+s.completed+"/"+(s.completed+remaining.length)+" · 실패 "+failed.length+(remaining.length?" · "+remaining[0]:""));
  setText("flow-action",active?(s.paused?"마무리 중":"일시정지"):remaining.length?"이어서 실행":"실패만 재시도");
  $("flow-action").disabled=localAction||s.paused||(s.busy&&!active);
  hide("batch-tools",!(s.batch_active||remaining.length||failed.length||s.batch_warning));
  hide("pause-batch",!s.batch_active);$("pause-batch").disabled=!!s.paused;
  setText("pause-batch",s.paused?"중지 요청됨":"현재 항목 후 멈춤");
  hide("resume-batch",s.batch_active||!remaining.length);
  $("resume-batch").disabled=s.busy||(!s.auto_develop&&!!s.preview);
  hide("clear-batch",s.batch_active||!(remaining.length||failed.length));$("clear-batch").disabled=s.busy;
  setText("batch-info",[
    (s.batch_active?"처리 중 포함 ":"남은 목표 ")+remaining.length+"건 · 실패 "+failed.length+"건",
    ...remaining.map(x=>"• "+x),...failed.map(x=>"실패 · "+x),
    s.paused?"현재 항목이 끝나면 멈춥니다.":"",
    !s.batch_active&&remaining.length?(s.preview&&!s.auto_develop?"기존 수정안 검토 후 이어서 실행할 수 있습니다.":"재개 시 소스를 새로 준비합니다. "+(s.batch_offline?"로컬 전용":"웹 조사 사용")):"",
    s.batch_warning].filter(Boolean).join("\n"));
  hide("failed-goals",!failed.length||!!remaining.length);
  hide("chat-review",!s.preview);
  const quality=s.preview?.goal==="채팅 답변 품질 향상";
  setText("chat-file",s.preview?"검토 대기 · "+s.preview.file:"");
  setText("rule-text",quality?(s.direct_answers?"핵심 답변 규칙 적용 중 · 소스 승인은 별도입니다.":"가능하다는 말 대신 핵심 답과 확인 방법을 먼저 제시하도록 설정할 수 있습니다."):"변경된 코드를 확인한 뒤 저장하세요.");
  hide("apply-rule",!quality);
  $("apply-rule").disabled=s.busy;$("direct-answers").disabled=s.busy;
  $("direct-answers").checked=s.direct_answers;
  setText("apply-rule",s.direct_answers?"기본 답변으로 복원":"이 PC 답변에 적용");
  hide("batch",!s.batch.length);setText("batch",s.batch.join("\n\n"));

  setText("version","v"+s.version);setText("engine",s.engine?(s.profile!=="fast"&&s.active_profile==="fast"?"0.6B 임시 연결":"로컬 AI 연결됨"):s.warming?"AI 준비 중":"AI 준비 전");$("engine").classList.toggle("ready",s.engine);
  const recentFailure=s.run_rows.filter(r=>r.status==="실패").at(-1);
  const reason=displayChat(s).error?.message||(!s.busy&&s.failed_goals.length?(recentFailure?recentFailure.task+" · "+recentFailure.note:"실패 "+s.failed_goals.length+"건 · 이전 기록에 원인이 없습니다. 대시보드에서 실패만 재시도하세요."):"")||(!s.busy&&/전송 보류|후처리 오류/.test(s.team)?s.team:"");
  setText("worker-error",reason);hide("worker-error",!reason);
  if(changed("cpu-config",[s.cpu_percent,s.quality_context])){
    $("cpu-share").value=String(s.cpu_percent);$("cpu-context").value=String(s.quality_context);
  }
  $("cpu-save").disabled=s.busy||s.warming||!!s.pair;
  const threads=Math.max(1,Math.floor(s.cpu_count*s.cpu_percent/100));
  setText("cpu-stats","사용 가능 "+s.cpu_count+"개 · 설정 "+threads+"개"+(s.engine&&s.active_threads?" · 실행 중 "+s.active_threads+"개 / "+s.active_context+" 토큰":""));
  setText("status-text",s.status);$("status-led").classList.toggle("live",s.busy||s.engine);
  hide("progress",!s.busy);
  if(s.progress===null)$("progress").removeAttribute("value");else $("progress").value=s.progress;
  setText("work-state",s.busy?"실행 중":s.error?"확인 필요":"대기");$("work-state").classList.toggle("live",s.busy);
  setText("activity-text",s.status);
  {
  const s=displayChat(state);
  if(changed("messages",[currentTab,s.history,s.pending,s.error,s.busy])){
    const container=$("messages"),scroller=$("conversation");
    const nearBottom=scroller.scrollHeight-scroller.scrollTop-scroller.clientHeight<90;
    container.replaceChildren();
    hide("welcome",!!currentTab||s.history.length>0||s.busy||!!s.pending||!!s.error);
    s.history.forEach((m,i)=>container.append(message(m.role,m.content,"",s.history[i-1]?.role==="user"?s.history[i-1].content:"")));
    if(s.pending&&!s.error)container.append(message("user",s.pending));
    if(s.busy&&!s.error)container.append(currentTab?message("assistant",s.active?"로컬 AI 답변 생성 중…":"앞선 작업을 마치면 답변합니다."):progressMessage());
    if(currentTab&&!s.history.length&&!s.pending&&!s.error)container.append(message("assistant","새 대화입니다. 다른 탭의 대화 내용은 여기에 포함되지 않습니다."));
    if(s.error){
      if(s.error.prompt)container.append(message("user",s.error.prompt));
      const box=message("assistant",s.error.message+(s.error.retry?"\n원래 설정으로 다시 시도할 수 있습니다.":""),"error");
      if(s.error.retry){
        const retry=node("button","같은 설정으로 다시 시도","outline");
        retry.onclick=async()=>{
          if(state?.busy)return;
          const {prompt}=s.error.retry;
          if(await action({...s.error.retry}) && $("prompt").value===prompt && !state?.error){
            $("prompt").value="";$("prompt").dispatchEvent(new Event("input"));
          }
        };
        box.append(retry);
      }
      container.append(box);
    }
    if(nearBottom||s.pending||s.error)requestAnimationFrame(()=>scroller.scrollTop=scroller.scrollHeight);
  }
  if(s.busy&&$("live-step")){
    const label=s.paused?"현재 작업을 마치고 멈춥니다":inlineStatus(s);
    if($("live-step").textContent!==label)setText("live-step",label);
    $("live-step").title=s.status;
  }
  if(!s.busy&&changed("failure",s.error)&&s.error?.prompt&&!$("prompt").value){$("prompt").value=s.error.prompt;setText("input-count",$("prompt").value.length+"/1000");}
  }
  if(!s.busy)inFlight="";
  if(changed("sources",s.sources)){
    $("source-list").replaceChildren();
    if(!s.sources.length)$("source-list").append(node("p","웹 조사 후 실제 출처가 표시됩니다.","small"));
    for(const item of s.sources){
      const card=node("div",undefined,"source-card"),href=allowedLink(item.url);
      const link=node(href?"a":"strong",item.title);
      if(href){link.href=href;link.target="_blank";link.rel="noopener noreferrer";}
      card.append(link,node("p",item.kind+" "+(item.license||"")),node("p",(item.excerpt||"").slice(0,160)));$("source-list").append(card);
    }
  }
  if(changed("preview",s.preview)){
    hide("preview",!s.preview);hide("preview-empty",!!s.preview);hide("review-link",!s.preview);
    if(s.preview){setText("preview-file",s.preview.goal+" · "+s.preview.file+" · "+s.preview.branch+" · 다음 대기 "+s.waiting+"건");setText("diff",s.preview.diff);setText("change-summary",s.preview.file+" · 검토 대기");}
    else setText("change-summary","검토 대기 중인 변경 없음");
  }
  if(changed("journal",s.journal)){
    const j=s.journal;
    $("share-errors").checked=j.enabled;
    $("send-errors").disabled=!j.count||j.busy;
    setText("error-status","대기 "+j.count+"건 · "+j.message);
    setText("error-events",j.events.map(e=>[e.utc,e.version,e.area,e.code,e.id].join(" · ")).join("\n")||"대기 기록 없음");
  }
  setText("bundle-count","검토 "+s.bundle.reviews.length+"건 · 업로드 대기 "+s.outbox.length+"건");
  hide("merge-report",!s.merge_report);setText("merge-report",s.merge_report);
  setText("publish-result",s.busy?s.status:s.team);
  if(changed("bundle",s.bundle.token)){
    const list=$("bundle-list");list.replaceChildren();
    for(const item of [...s.bundle.reviews,...s.outbox]){
      const d=node("details");d.append(node("summary",item.file),node("pre",item.diff,"diff"));list.append(d);
    }
    if(!list.children.length)list.append(node("p","전송할 변경이 없습니다."));
  }
  if(changed("sent",s.sent)){
    const sent=$("sent-history");sent.replaceChildren();
    if(!s.sent.length)sent.append(node("p","아직 업로드한 항목이 없습니다.","small"));
    for(const item of s.sent){
      const link=node("a",item.file+" · "+item.sha.slice(0,12));
      link.href="https://github.com/kph4827-commits/kimhorepo/commit/"+item.sha;
      link.target="_blank";link.rel="noopener noreferrer";
      sent.append(link,node("p",new Date(item.date).toLocaleString("ko-KR"),"small"));
    }
  }
  if(changed("outbox",s.outbox)){
    const list=$("outbox");list.replaceChildren();
    if(!s.outbox.length)list.append(node("p","대기 중인 변경 없음"));
    for(const item of s.outbox){
      const card=node("details",undefined,"note-card");
      card.append(node("summary",(item.automatic?"자동 저장 · ":"")+item.file+" · "+(item.sha?"커밋 "+item.sha.slice(0,12):"Git 패치")+" · "+item.id),node("pre",item.diff,"diff"));
      if(item.reason){
        const when=item.failed_at?new Date(item.failed_at).toLocaleString("ko-KR")+" · ":"";
        list.append(node("p",item.file+" · "+when+(item.attempts?"전송 실패 "+item.attempts+"회 · ":"")+item.reason,"global-error"));
      }
      const backup=node("button","소스와 패치 ZIP 저장","outline");
      backup.onclick=async()=>{
        try {
          const res=await fetch("/api/backup/"+encodeURIComponent(item.id),{headers:{Authorization:"Bearer "+token},cache:"no-store",credentials:"omit",redirect:"error"});
          if(!res.ok)throw new Error();
          const a=node("a");a.href=URL.createObjectURL(await res.blob());a.download="Kimho_"+item.id+".zip";a.click();setTimeout(()=>URL.revokeObjectURL(a.href),15000);
        }catch(e){error("백업을 만들 수 없습니다. 저장 파일을 확인하세요.");}
      };
      const merge=node("button","공유 브랜치에 병합","outline");
      merge.onclick=()=>{if(confirm(item.file+" 변경을 공개 공유 브랜치에 병합하고 빌드할까요?"))action({action:"merge-local",id:item.id,diff:item.diff,confirmed:true});};
      card.append(backup,merge);list.append(card);
    }
  }
  setText("github-result",s.github+(s.last_sync?"\n최근 동기화 커밋: "+s.last_sync:""));
  setText("pair-result",s.pair?"주소: "+s.pair.url+"\n인증서 지문: "+s.pair.pin+"\n허용 IP: "+s.pair.peer:"연결 전");
  setText("diagnostic",s.diagnostic);
  if(changed("saved",s.saved)){
    $("saved-list").replaceChildren();
    if(!s.saved.length)$("saved-list").append(node("p","저장한 대화 없음","small"));
    for(const item of s.saved){
      const row=node("div",undefined,"saved-row"),open=node("button",item.title,"saved-open"),del=node("button","×","saved-delete");
      open.title=item.title;open.addEventListener("click",async()=>{if(!state.history.length||confirm("기본 대화를 저장 기록으로 교체할까요?")){if(await action({action:"load",id:item.id}))selectTab("");}});
      del.title="삭제";del.addEventListener("click",()=>{if(confirm("저장한 대화를 삭제할까요?"))action({action:"delete",id:item.id});});
      row.append(open,del);$("saved-list").append(row);
    }
  }
  if(changed("videos",s.videos)){
    $("video-list").replaceChildren();
    for(const item of [...s.videos].reverse()){
      const row=node("div",undefined,"video-row"),label=node("span",item.seconds+"초 · "+({done:"완료",queued:"대기",running:"생성 중",failed:"실패",cancelled:"중지됨"}[item.state]||item.state));
      row.append(label);
      if(item.state==="done"){const play=node("button","미리보기","outline");play.addEventListener("click",()=>previewVideo(item.id));row.append(play);}
      if(item.error)label.append(node("small"," · "+item.error));
      $("video-list").append(row);
    }
  }
  if(changed("release",s.release)){
    const info=$("release-info");info.replaceChildren();
    if(!s.release)info.textContent="확인 전";
    else if(s.release.current)info.textContent="현재 최신 버전입니다.";
    else{
      info.append(node("p","새 버전 "+s.release.tag+" · SHA256: "+s.release.sha256));
      const href=allowedLink(s.release.url);
      if(href){const a=node("a","GitHub 새 EXE 다운로드");a.href=href;a.target="_blank";a.rel="noopener noreferrer";info.append(a);}
    }
  }
  updateControls();
}
async function refresh(){
  if(pollBusy||stopped)return;
  pollBusy=true;
  try{
    const {response,data}=await fetchJSON("/api/state");
    if(!response.ok){error("로컬 브라우저 인증이 필요합니다. Kimho AI 실행 창에서 브라우저를 다시 열어 주세요.");return;}
    draw(data);
  }catch{error("로컬 연결이 끊어졌습니다. Kimho AI 프로그램을 다시 열어 주세요.");}
  finally{pollBusy=false;}
}
$("preview-command").onclick=async()=>{
  const input=$("prompt"),text=input.value.trim();
  if(!text||state?.busy||localAction)return;
  await action({action:"chat",mode:"auto",prompt:text.startsWith("/인식 ")?text:"/인식 "+text,offline:true});
  input.focus();
  if(input.value.trim()===text)input.select();
};
function showCommands(){
  const dialog=$("command-dialog");
  if(dialog.open)return;
  const search=$("command-filter");
  search.value="";
  const render=()=>{
    const box=$("command-list");
    box.replaceChildren();
    const folded=value=>value.replace(/\s/g,"").toLowerCase();
    for(const [name,desc] of state?.commands||[]){
      if(!folded(name+desc).includes(folded(search.value)))continue;
      const item=node("button",undefined,"command-choice");
      item.type="button";
      item.append(node("strong",name),node("span",desc,"small"));
      item.disabled=!!state?.busy&&!state.live_commands.includes(name);
      item.onclick=()=>{
        const input=$("prompt");
        if(input.value.trim() && input.value.trim()!=="/" && !confirm("현재 입력을 선택한 명령으로 바꿀까요?"))return;
        dialog.close();
        setMode("auto");input.value=name;
        input.dispatchEvent(new Event("input"));input.focus();
      };
      box.append(item);
    }
    if(!box.children.length)box.append(node("p","검색 결과가 없습니다.","small"));
  };
  search.oninput=render;
  dialog.onkeydown=e=>{
    if(e.isComposing)return;
    const choices=[...$("command-list").querySelectorAll("button:enabled")];
    if(!choices.length)return;
    if(e.key==="Enter"&&e.target===search){e.preventDefault();choices[0].click();}
    if(["ArrowDown","ArrowUp"].includes(e.key)){
      e.preventDefault();
      const next=choices.indexOf(e.target)+(e.key==="ArrowDown"?1:-1);
      (choices[next]||search).focus();
    }
  };
  render();dialog.showModal();search.focus();
}
$("commands-open").onclick=showCommands;
document.addEventListener("keydown",event=>{
  if((event.ctrlKey||event.metaKey)&&event.key==="/"&&!event.isComposing&&state){
    event.preventDefault();showCommands();
  }
});
$("commands-close").onclick=()=>$("command-dialog").close();
$("flow-list").onclick=()=>action({action:"chat",mode:"auto",prompt:"작업 목록"});
$("flow-action").onclick=()=>action({action:"chat",mode:"auto",prompt:state.batch_active?"연속개선 멈춰":state.remaining.length?"연속개선 재개":"실패만 재시도"});
async function submitPrompt(){
  const caption=$("prompt").value.trim().match(/^\/?(?:영상\s*)?자막\s*(?:생성|만들기|만들어줘)?\s*[:：]\s*([\s\S]+)$/u);
  if(caption&&mode!=="web"&&mode!=="develop"){
    if(caption[1].length>750){error("대본은 750자 이내로 입력하세요.");return;}
    if($("cue-rows").children.length&&!confirm("편집 중인 자막을 새 대본으로 교체할까요?"))return;
    $("script-text").value=caption[1];goPage("video");splitScript();return;
  }
  if(currentTab){
    const tab=currentTab,prompt=$("prompt").value.trim();
    if(!prompt||localAction||state.tabs[tab].pending)return;
    if(await action({action:"tab-chat",tab,prompt,style:$("style").value,offline:$("offline").checked})&&currentTab===tab&&$("prompt").value.trim()===prompt){
      $("prompt").value="";$("prompt").dispatchEvent(new Event("input"));
    }
    return;
  }
  const prompt=$("prompt").value.trim();if(!prompt||(state?.busy&&!state?.batch_active)||localAction)return;
  inFlight=prompt;
  if(await action({action:"chat",prompt,mode:state?.batch_active?"auto":mode,offline:$("offline").checked,style:$("style").value})){
    if($("prompt").value.trim()===prompt && !state?.error)$("prompt").value="";
    setText("input-count",$("prompt").value.length+"/1000");
  }else inFlight="";
  updateControls();$("prompt").focus();
}
async function previewVideo(id){
  try{
    const response=await fetch("/api/video/"+encodeURIComponent(id),{headers:{Authorization:"Bearer "+token},credentials:"omit",redirect:"error"});
    if(!response.ok)throw Error();
    if(videoUrl)URL.revokeObjectURL(videoUrl);
    videoUrl=URL.createObjectURL(await response.blob());$("video-player").src=videoUrl;$("video-save").href=videoUrl;hide("video-player",false);hide("video-save",false);
  }catch{error("영상 재생 실패");}
}
document.querySelectorAll(".nav").forEach(b=>b.addEventListener("click",()=>goPage(b.dataset.page)));
document.querySelectorAll(".mode").forEach(b=>b.addEventListener("click",()=>setMode(b.dataset.mode)));
document.querySelectorAll("[data-suggestion]").forEach(b=>b.addEventListener("click",()=>{setMode(b.dataset.mode);$("prompt").value=b.dataset.suggestion;$("prompt").dispatchEvent(new Event("input"));$("prompt").focus();}));
$("menu").addEventListener("click",()=>$("sidebar").classList.toggle("open"));
$("prompt").addEventListener("input",()=>{setText("input-count",$("prompt").value.length+"/1000");updateControls();});
$("prompt").addEventListener("keydown",e=>{if(e.key==="Enter"&&!e.shiftKey&&!e.isComposing&&e.keyCode!==229){e.preventDefault();submitPrompt();}});
$("send").addEventListener("click",submitPrompt);
$("start-ai").addEventListener("click",()=>action({action:"start"}));
$("new-chat").onclick=async()=>{
  const tab=Array.from(crypto.getRandomValues(new Uint8Array(8)),n=>n.toString(16).padStart(2,"0")).join("");
  if(await action({action:"tab-new",tab})){if(!state.tabs[tab])await refresh();if(state.tabs[tab])selectTab(tab);}
};
$("close-tab").addEventListener("click",async()=>{
  if(currentTab){
    const tab=currentTab;
    if(!confirm("저장하지 않은 대화도 함께 닫을까요?"))return;
    selectTab("");if(await action({action:"tab-close",tab}))drafts.delete(tab);
    return;
  }
  if(!state.history.length||confirm("현재 대화를 비우고 새 대화를 시작할까요?")){if(await action({action:"new"})){goPage("chat");$("prompt").value="";updateControls();}}});
$("save-chat").addEventListener("click",()=>action(currentTab?{action:"tab-save",tab:currentTab}:{action:"save"}));
$("export-chat").addEventListener("click",()=>{if(!displayChat(state).history.length){error("저장할 대화가 없습니다.");return;}const blob=new Blob([displayChat(state).history.map(m=>(m.role==="user"?"나":"Kimho AI")+"\n"+m.content).join("\n\n")],{type:"text/plain;charset=utf-8"});const url=URL.createObjectURL(blob),a=node("a");a.href=url;a.download="Kimho_AI_chat.txt";a.click();setTimeout(()=>URL.revokeObjectURL(url),3000);});
$("develop-send").addEventListener("click",async()=>{const goal=$("goal").value.trim();if(!goal){error("개선 목표를 입력하세요.");return;}await action({action:"chat",prompt:goal,mode:"develop",offline:$("offline").checked});});
$("review-link").addEventListener("click",()=>goPage("develop"));
$("approve").addEventListener("click",()=>{if(state?.preview&&confirm("이 변경을 공개 공유 브랜치에 병합하고 빌드할까요?"))action({action:"publish",approval:state.preview.id,confirmed:true});});
$("discard").addEventListener("click",()=>{if(confirm("아직 적용하지 않은 수정안을 폐기할까요?"))action({action:"discard"});});
$("github-connect").addEventListener("click",()=>action({action:"chat",mode:"auto",prompt:"/github 연결"}));
$("github-status").addEventListener("click",()=>action({action:"chat",mode:"auto",prompt:"/github 상태"}));
$("pair-connect").addEventListener("click",()=>{if(confirm("입력한 PC와 등록 S24 IP 사이의 보안 연결을 시작할까요?"))action({action:"pair",host:$("pc-ip").value.trim(),peer:$("phone-ip").value.trim(),key:$("phone-key").value.trim(),confirmed:true});});
$("pair-stop").addEventListener("click",()=>action({action:"unpair"}));
document.querySelectorAll(".video-create").forEach(b=>b.addEventListener("click",()=>action({action:"video",seconds:Number(b.dataset.seconds)})));
$("diagnose").addEventListener("click",()=>action({action:"diagnose"}));
$("update").addEventListener("click",()=>action({action:"update"}));
$("quit").addEventListener("click",async()=>{if(confirm("Kimho AI 로컬 프로그램을 종료할까요?")){if(await action({action:"quit",confirmed:true})){stopped=true;error("Kimho AI가 종료되었습니다.");}}});
if(!token){error("Kimho AI 실행 창에서 브라우저를 다시 열어 주세요.");}
else{refresh();setInterval(refresh,850);$("prompt").focus();}

$("profile").onchange=async()=>{
  const profile=$("profile").value;
  if(!state)return;
  const cap=state.capacity[profile];
  if(cap&&!cap.fits){error("여유 RAM "+(cap.minimum/2**30).toFixed(1)+" GiB, 디스크 "+(cap.space/2**30).toFixed(1)+" GiB 이상을 확보하세요.");$("profile").value=state.profile;return;}
  const tip=cap?"Qwen3 "+(profile==="large"?"8B":"32B")+" · 모델 "+(cap.bytes/1e9).toFixed(2)+"GB. CPU에서 느릴 수 있습니다.":profile==="quality"?"고급 Qwen3 4B 모델은 약 2.5GB이며 CPU 응답이 느려질 수 있습니다.":"빠른 Qwen3 0.6B 모델로 변경합니다.";
  if(confirm(tip+" 현재 AI와 S24 연결을 종료하고 다음 질문부터 사용할까요?")){
    await action({action:"profile",profile,confirmed:true});
  }else $("profile").value=state.profile;
};

$("offline").onchange=()=>setText("develop-send",$("offline").checked?"로컬 소스로 개선안 생성":"웹 조사 및 개선안 생성");
$("login").onclick=()=>{if(confirm("Git Credential Manager의 로그인 창을 허용하고 푸시 모의 검사를 실행합니다. 앱에 비밀번호를 입력하지 마세요."))action({action:"login",confirmed:true});};
$("local-save").onclick=()=>{if(state.preview&&confirm("검토한 변경을 로컬에 보관할까요? 원격에는 전송하지 않습니다."))action({action:"publish",approval:state.preview.id,confirmed:true,local:true});};

function fillGoals(items,append=false){
  if(!append&&$("goal").value.trim()&&!confirm("현재 입력한 목표를 교체할까요?"))return;
  $("goal").value=items.join("\n");$("goal").rows=Math.min(12,Math.max(3,items.length));$("goal").dispatchEvent(new Event("input"));$("goal").focus();
}
$("batch-preset").onclick=()=>fillGoals(["채팅 답변에서 핵심 결론 먼저 제시","대화 맥락에서 정정 내용 우선 반영","웹검색 자료 중복 줄이기","예제 GIF 프레임 수 검증","GitHub 상태 오류 안내 구체화","스토리 시간 검증 개선","영상 보간 경계값 처리","카메라 좌표 유효성 검사"]);
$("failed-goals").onclick=()=>fillGoals(state.failed_goals);
$("local-check").onclick=()=>action({action:"local-check"});

$("pause-batch").onclick=()=>action({action:"pause-batch"});
$("clear-batch").onclick=()=>{if(confirm("남은 목표와 실패 목록만 지울까요? 수정안과 업로드 대기 항목은 유지됩니다."))action({action:"clear-batch",confirmed:true});};
$("resume-batch").onclick=()=>{if(state?.remaining.length)action({action:"chat",prompt:state.remaining.join("\n"),mode:"develop",offline:state.batch_offline});};

$("chat-open-review").onclick=()=>goPage("develop");
$("apply-rule").onclick=()=>action({action:"direct-answers",enabled:!state.direct_answers});
$("direct-answers").onchange=()=>action({action:"direct-answers",enabled:$("direct-answers").checked});

$("self-run").onclick=async()=>{
  if(await action({action:"chat",prompt:"자체 기능개선 실행",mode:"auto",offline:$("offline").checked}))goPage("chat");
};
$("automatic-repair").onchange=()=>action({action:"automatic-repair",enabled:$("automatic-repair").checked});
$("auto-develop").onchange=()=>action({action:"auto-develop",enabled:$("auto-develop").checked});
$("outbox-link").onclick=()=>{goPage("develop");$("outbox").scrollIntoView({block:"center"});};

$("share-errors").onchange=()=>action({action:"share-errors",enabled:$("share-errors").checked});
$("send-errors").onclick=()=>action({action:"send-errors",confirmed:true});

function reportBrowserError(){
  if(token&&!stopped)fetchJSON("/api/action",{action:"browser-error"}).catch(()=>{});
}
window.addEventListener("error",reportBrowserError);
window.addEventListener("unhandledrejection",reportBrowserError);
$("bulk-plan").onclick=()=>fillGoals(state.bulk);
$("goal").oninput=()=>{
  const value=$("goal").value;
  setText("goal-count",value.split(/[;；\n]+/).filter(x=>x.trim()).length+" / 50건 · 각 500자 · "+value.length+" / 12,000자");
};
$("goal-file").onchange=async e=>{
  const file=e.target.files[0];e.target.value="";
  if(!file)return;
  if(file.size>64000)return error("64KB 이하 UTF-8 TXT를 선택하세요.");
  try{
    const text=new TextDecoder("utf-8",{fatal:true}).decode(await file.arrayBuffer()).trim().replace(/\r\n?/g,"\n");
    if(!text||text.length>12000||text.includes("\0"))return error("텍스트 파일을 1~12,000자로 입력하세요.");
    error("");fillGoals(text.split("\n"));
  }catch{error("UTF-8 텍스트 파일을 읽지 못했습니다.");}
};
$("backup-all").onclick=async()=>{
  try{
    const response=await fetch("/api/backup-all",{headers:{Authorization:"Bearer "+token},cache:"no-store",credentials:"omit",redirect:"error"});
    if(!response.ok)throw new Error();
    const a=node("a");a.href=URL.createObjectURL(await response.blob());a.download="Kimho_Outbox.zip";a.click();setTimeout(()=>URL.revokeObjectURL(a.href),15000);
  }catch{error("대기 소스 백업 실패 · 파일을 확인하세요.");}
};

$("keep-hot").onchange=()=>action({action:"keep-hot",enabled:$("keep-hot").checked});
for(const key of ["auto-sync","auto-launch","repair"]){
  $(key).onchange=async()=>{
    const enabled=$(key).checked;
    const msg=key==="repair"?"병합 실패 시 검토했던 코드가 달라질 수 있습니다. 로컬 AI가 다시 작성한 함수를 재검사 후 공개 공유 브랜치로 전송할까요?":key==="auto-sync"?"새 온라인 자동 개발 소스와 건수를 공개 GitHub에 자동 전송하고 병합할까요?":"공유 브랜치의 AI 코드가 포함된 서명 없는 EXE를 테스트 후 자동 실행할까요? 현재 대화는 이 PC에 저장됩니다.";
    if(enabled&&!confirm(msg)){$(key).checked=false;return;}
    await action({action:key,enabled,confirmed:true});
  };
}

const areas={examples:["예제","입력값 검사와 오류 안내 개선"],kimho_android:["Android","영상 작업 상태 조회 오류 처리 개선"],video_engine:["영상 엔진","입력 범위 검증 개선"],scripts:["스크립트","검증 실패 원인 안내 개선"]};
let chosenArea="";
const repoURL="https://github.com/kph4827-commits/kimhorepo";
function showFile(){
  const path=$("source-file").value, a=$("file-link");
  a.hidden=!path;
  if(path)a.href=repoURL+"/blob/"+(state.catalog.sha||"kimho-pc-sync/live")+"/"+path;
  else a.removeAttribute("href");
}
$("source-file").onchange=showFile;
function chooseArea(key,keep=""){
  chosenArea=key;
  const files=$("source-file");
  const options=(state.catalog.available||state.targets).filter(x=>x.startsWith(key+"/"));
  files.replaceChildren(...options.map(path=>new Option(path,path)));
  if(options.includes(keep))files.value=keep;
  showFile();
  $("insert-goal").disabled=!options.length;
  $("folder-link").href=repoURL+"/tree/"+(state.catalog.sha||"kimho-pc-sync/live")+"/"+key;
  setText("area-info",key+" · 수정 가능 "+options.length+"개"+(key==="kimho_android"?" · Python 브리지의 영상 작업 상태 함수만 수정합니다. Kotlin 파일은 폴더에서 확인하세요.":" · 목표를 추가한 뒤 필요한 내용을 편집하세요."));
  document.querySelectorAll("[data-area]").forEach(b=>b.setAttribute("aria-pressed",String(b.dataset.area===key)));
}
function drawCatalog(s){
  const grid=$("area-buttons");grid.replaceChildren();
  for(const [key,[label]] of Object.entries(areas)){
    const b=node("button");b.dataset.area=key;b.setAttribute("aria-pressed","false");
    const count=s.catalog.counts?.[key];
    b.append(node("strong",label),node("small",count==null?key:count+"개 파일"));
    b.onclick=()=>chooseArea(key);grid.append(b);
  }
  if(chosenArea)chooseArea(chosenArea,$("source-file").value);
  else $("insert-goal").disabled=true;
  if(s.catalog.sha)setText("source-sha","수신 · "+s.catalog.sha.slice(0,12));
  const list=$("change-list");list.replaceChildren();
  const changes=s.catalog.changed||[];
  $("last-changes").hidden=!changes.length;
  setText("change-title","최근 커밋에서 바뀐 파일 "+(s.catalog.changed_count||0)+"개");
  for(const path of changes.slice(0,8)){
    if(s.catalog.available?.includes(path)){
      const pick=node("button",path,"outline");
      pick.onclick=()=>{chooseArea(path.split("/")[0],path);$("insert-goal").focus();};
      list.append(pick);
    }else list.append(node("small",path));
  }
  if(changes.length){
    const a=node("a","전체 변경 보기 ↗");a.target="_blank";a.rel="noopener noreferrer";
    a.href=repoURL+"/commit/"+s.catalog.sha;list.append(a);
  }
  historyPage=0;drawHistory();
}
let historyPage=0;
function drawHistory(){
  const c=state.catalog, rows=c.history||[],pages=Math.max(1,Math.ceil(rows.length/5));
  historyPage=Math.max(0,Math.min(historyPage,pages-1));
  const log=$("source-log");log.replaceChildren();
  setText("page-no",(historyPage+1)+" / "+pages);
  $("older-prev").disabled=!historyPage;$("older-next").disabled=historyPage+1>=pages;
  for(const row of rows.slice(historyPage*5,historyPage*5+5)){
    const sha=row.slice(0,64),a=node("a",row.slice(0,9)+"  "+row.slice(65));
    a.target="_blank";a.rel="noopener noreferrer";a.href=repoURL+"/commit/"+sha;log.append(a);
    const files=c.touched?.[sha]||[];
    if(files.length)log.append(node("small",files.join(" · ")));
  }
  if(!rows.length)log.append(node("p","지금 동기화를 눌러 최근 커밋을 확인하세요."));
}
$("older-prev").onclick=()=>{historyPage--;drawHistory();};
$("older-next").onclick=()=>{historyPage++;drawHistory();};
$("cpu-save").onclick=()=>action({action:"cpu",percent:Number($("cpu-share").value),context:Number($("cpu-context").value)});
$("direct-send").onclick=()=>action({action:"publish-all",isolate:true,token:state.bundle.token,confirmed:true});
$("stop-work").onclick=()=>action({action:"stop-work"});
$("merge-check").onclick=()=>action({action:"merge-check"});
$("publish-compatible").onclick=()=>{
  const b=state.bundle;
  if(b.files.length&&confirm(b.files.length+"건 중 충돌한 파일은 PC에 남기고 나머지 변경을 재검사한 뒤 공개 공유 브랜치에 올릴까요?\n"+[...new Set(b.files)].join("\n")))
    action({action:"publish-all",isolate:true,token:b.token,confirmed:true});
};
$("publish-all").onclick=()=>{
  const b=state.bundle;
  if(b.files.length&&confirm("수정안과 업로드 대기 "+b.files.length+"건을 최신 소스와 병합하고 연관 파일의 import까지 검증해 공개 kimho-pc-sync/live에 한 번에 전송할까요?\n"+[...new Set(b.files)].join("\n")))
    action({action:"publish-all",token:b.token,confirmed:true});
};
$("watch-source").onchange=()=>action({action:"watch-source",enabled:$("watch-source").checked});
$("refresh-source").onclick=()=>action({action:"refresh-source"});
$("insert-goal").onclick=()=>{
  const path=$("source-file").value;if(!path||!chosenArea)return;
  const lines=$("goal").value.trim().split("\n").filter(Boolean);
  const task=path+" "+areas[chosenArea][1];
  if(!lines.includes(task))lines.push(task);
  if(lines.length>50||lines.join("\n").length>12000){error("목표는 50개, 총 12,000자까지입니다.");return;}
  fillGoals(lines,true);$("goals").scrollIntoView({block:"start"});
};
document.querySelectorAll("[data-jump]").forEach(b=>b.onclick=() => $(b.dataset.jump).scrollIntoView({block:"start"}));

function splitScript(){
  const pieces=$("script-text").value.trim().split(/\n+|(?<=[.!?。！？])\s+/u).flatMap(line=>line.trim().match(/.{1,16}/gu)||[]).map(s=>s.trim()).filter(Boolean);
  if(!pieces.length||pieces.length>24){error("대본을 1~24개의 자막으로 나눌 수 있도록 길이를 조정하세요.");return;}
  const total=Number($("cue-length").value)*1000;
  const weight=pieces.reduce((n,x)=>n+x.length,0);
  let offset=0;
  const cues=pieces.map(text=>{
    const start=Math.round(total*offset/weight);offset+=text.length;
    return {text,start,end:Math.round(total*offset/weight)};
  });
  drawCues(cues);
}
function drawCues(cues){
  $("cue-rows").replaceChildren();error("");
  for(const {text,start,end} of cues){
    const row=node("div",undefined,"cue-row");
    for(const [label,value] of [["시작",start],["끝",end]]){
      const time=node("input");time.type="number";time.step="0.001";time.min="0";time.max=$("cue-length").value;
      time.value=String(value/1000);time.setAttribute("aria-label",label+" 초");row.append(time);
    }
    const content=node("input");content.type="text";content.value=text;content.maxLength=32;content.setAttribute("aria-label","자막 내용");
    const del=node("button","삭제","outline");del.onclick=()=>row.remove();row.append(content,del);
    $("cue-rows").append(row);
  }
}
function readCues(){
  const cues=[];let last=0;
  if(!$("cue-rows").children.length)splitScript();
  for(const row of $("cue-rows").children){
    const [a,b,c]=row.querySelectorAll("input"),start=Math.round(a.valueAsNumber*1000),end=Math.round(b.valueAsNumber*1000),text=c.value.trim();
    if(!(start>=last&&start<end&&end<=Number($("cue-length").value)*1000&&text)){error((cues.length+1)+"번 자막의 시간, 겹침, 문구를 확인하세요.");return;}
    cues.push({start,end,text});last=end;
  }
  if(cues.length){error("");return cues;}
}
$("split-script").onclick=splitScript;
for(const id of ["script-text","cue-length"])$(id).oninput=()=>$("cue-rows").replaceChildren();
$("caption-video").onclick=()=>{
  const cues=readCues();if(cues)action({action:"video",seconds:Number($("cue-length").value),captions:{cues,style:$("cue-style").value}});
};
$("srt").onclick=()=>{
  const cues=readCues();if(!cues)return;
  const stamp=ms=>new Date(ms).toISOString().slice(11,23).replace(".",",");
  const srt=cues.map((c,i)=>(i+1)+"\r\n"+stamp(c.start)+" --> "+stamp(c.end)+"\r\n"+c.text+"\r\n").join("\r\n");
  const link=node("a");link.download="Kimho_AI.srt";link.href=URL.createObjectURL(new Blob(["\ufeff",srt],{type:"text/plain;charset=utf-8"}));
  link.click();setTimeout(()=>URL.revokeObjectURL(link.href),3000);
};
$("srt-import").onchange=async e=>{
  const f=e.target.files[0];e.target.value="";if(!f)return;
  try{
    if(f.size>64000)throw Error("64KB 이하의 SRT를 선택하세요.");
    const raw=new TextDecoder("utf-8",{fatal:true}).decode(await f.arrayBuffer()).replace(/\r/g,"").trim();
    const cues=[];let last=0;
    for(const block of raw.split(/\n[ \t]*\n+/)){
      const m=block.match(/^\d+\n00:00:(\d\d)[,.](\d{3})\s*-->\s*00:00:(\d\d)[,.](\d{3})\n([\s\S]+)$/);
      if(!m)throw Error("UTF-8 SRT의 순서 번호와 시간을 확인하세요.");
      const start=1000*Number(m[1])+Number(m[2]),end=1000*Number(m[3])+Number(m[4]),text=m[5].replace(/\s+/g," ").trim();
      if(!text||text.length>32||start<last||end<=start||end>8000||cues.length>=24)throw Error("시간 겹침 없이 8초 이내, 24구간, 구간당 32자까지 가능합니다.");
      cues.push({start,end,text});last=end;
    }
    if($("cue-rows").children.length&&!confirm("기존 편집 내용을 불러온 SRT로 교체할까요?"))return;
    $("cue-length").value=String([2,4,8].find(n=>n*1000>=last));
    $("script-text").value=cues.map(c=>c.text).join("\n");
    drawCues(cues);
  }catch(err){error("SRT 불러오기 실패 · "+err.message);}
};
