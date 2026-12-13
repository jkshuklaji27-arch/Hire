/* ================= Backend state ================= */
let JOBS = [];
let APPLICATIONS = [];

const CATS = ["IT", "Marketing", "Design", "Finance"];
const LOCS = ["Remote", "On-site", "Hybrid"];
const TYPES = ["Full-time", "Part-time", "Internship"];

/* Home page banner images */
const BANNERS = [
  "/static/images/b1.jpeg",
  "/static/images/b2.jpeg",
  "/static/images/b3.jpeg",
  "/static/images/b4.jpeg",
];
const SLIDE_MS = 5000;

/* ================= Helpers / state ================= */
const $ = (selector) => document.querySelector(selector);
const esc = (value) =>
  String(value).replace(/[&<>"']/g, (character) => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#39;",
  })[character]);

const store = {
  get me() {
    try {
      return JSON.parse(sessionStorage.getItem("hire_me"));
    } catch {
      return null;
    }
  },
  set me(value) {
    try {
      if (value) {
        sessionStorage.setItem("hire_me", JSON.stringify(value));
      } else {
        sessionStorage.removeItem("hire_me");
      }
    } catch {}
  },
};

const APP_STATUSES = ["Applied", "In Review", "Shortlisted", "Interview", "Rejected"];
const applicationDate = (value) => {
  const isDateOnly = typeof value === "string" && /^\d{4}-\d{2}-\d{2}$/.test(value);
  const date = new Date(isDateOnly ? `${value}T00:00:00` : value);
  return value && !Number.isNaN(date.getTime())
    ? date.toLocaleDateString()
    : "Date unavailable";
};
function getApplications() {
  return APPLICATIONS;
}
function csrfToken() {
  const cookie = document.cookie
    .split("; ")
    .find((item) => item.startsWith("csrftoken="));
  return cookie ? decodeURIComponent(cookie.slice("csrftoken=".length)) : "";
}
async function api(url, options = {}) {
  const method = (options.method || "GET").toUpperCase();
  const headers = { ...(options.headers || {}) };
  let body = options.body;

  if (body && !(body instanceof FormData)) {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(body);
  }
  if (!["GET", "HEAD", "OPTIONS"].includes(method)) {
    headers["X-CSRFToken"] = csrfToken();
  }

  const response = await fetch(url, {
    ...options,
    method,
    headers,
    body,
    credentials: "same-origin",
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(data.error || `Request failed (${response.status})`);
  }
  return data;
}
const dash = (role) => ({
  seeker: "#/seeker",
  recruiter: "#/recruiter",
})[role];
const defaultFilters = () => ({
  q: "",
  cat: "",
  loc: "",
  type: "",
  maxSal: 20,
  sort: "new",
});
let filters = defaultFilters();
let sliderTimer = null;

function toast(msg,kind){
  const t=document.createElement('div'); t.className='toast'+(kind==='err'?' err':''); t.textContent=msg;
  $('#toasts').append(t); setTimeout(()=>t.remove(),3000);
}
function renderNav(){
  const me=store.me;
  const accountLinks = me && ['seeker', 'recruiter'].includes(me.role)
    ? `<a href="#/profile">My profile</a><a href="${dash(me.role)}">Dashboard</a>${me.role==='recruiter'?'<a href="#/recruiter/jobs">Manage jobs</a>':''}`
    : '';
  $('#nav').innerHTML='<a href="#/jobs">Find jobs</a><a href="/about/">About</a>'+(me
    ?`${accountLinks}<button id="out">Log out</button>`
    :'<a href="#/login">Log in</a><a class="signup" href="#/register">Sign up</a>');
  const o=$('#out'); if(o) o.onclick=async()=>{
    try{await api('/api/logout/',{method:'POST'});store.me=null;toast('Logged out');location.hash='#/'}
    catch(error){toast(error.message,'err')}
  };
}

/* ================= Hero image slider ================= */
/* Slides move right-to-left every five seconds and pause while hovered. */
function startSlider(hero){
  const n=BANNERS.length, track=hero.querySelector('.slide-track'), dots=hero.querySelectorAll('.dots i');
  // Append a clone of the first slide so the track can advance right-to-left without a visible reset.
  const items=[...BANNERS,BANNERS[0]];
  track.innerHTML=items.map(u=>`<div class="slide" style="background-image:url('${u}')"></div>`).join('');
  let i=0;
  const go=(anim)=>{
    track.classList.toggle('anim',anim);
    track.style.transform=`translateX(-${i*100}%)`;
    const cur=i===n?0:i; dots.forEach((d,k)=>d.classList.toggle('on',k===cur));
  };
  go(false);
  track.addEventListener('transitionend',()=>{ if(i===n){ i=0; go(false); } });
  const tick=()=>{ i++; go(true); };
  const play=()=>{ clearInterval(sliderTimer); sliderTimer=setInterval(tick,SLIDE_MS); };
  const stop=()=>clearInterval(sliderTimer);
  hero.addEventListener('mouseenter',stop);
  hero.addEventListener('mouseleave',play);
  play();
}

/* ================= Components ================= */
function jobCard(j){
  return `<article class="card">
    <div class="card-top"><div class="avatar">${esc(j.company[0])}</div>
      <div><h3>${esc(j.title)}</h3><p class="muted">${esc(j.company)}</p></div></div>
    <div class="pills"><span class="pill">${j.loc}</span><span class="pill">${j.type}</span><span class="pill">₹${j.min}–${j.max} LPA</span></div>
    <div class="card-foot"><span class="muted">${j.days===0?'Posted today':j.days===1?'Posted yesterday':j.days+' days ago'}</span>
      <button class="link" data-job="${j.id}">View details</button></div></article>`;
}
const skeletons=n=>Array.from({length:n},()=>`<div class="card"><div class="skel" style="height:44px;width:44px"></div><div class="skel" style="height:16px;width:75%"></div><div class="skel" style="height:12px;width:50%"></div><div class="skel" style="height:32px"></div></div>`).join('');
const bindJobs=()=>document.querySelectorAll('[data-job]').forEach(b=>b.onclick=()=>openJob(+b.dataset.job));

function openJob(id){
  const j=JOBS.find(x=>x.id===id), me=store.me, m=$('#modal');
  m.innerHTML=`<div class="modal-box" role="dialog" aria-modal="true">
    <div class="modal-head"><div><h2>${esc(j.title)}</h2><p class="muted">${esc(j.company)} · ${j.loc} · ${j.type}</p></div>
      <button id="x" class="close" aria-label="Close">×</button></div>
    <p class="link" style="margin-top:16px">₹${j.min}–${j.max} LPA</p>
    <p style="margin-top:12px">${esc(j.desc)}</p>
    <div class="pills" style="margin-top:16px">${j.skills.map(s=>`<span class="pill">${esc(s)}</span>`).join('')}</div>
    <div id="apply" class="apply"></div></div>`;
  m.classList.remove('hidden');
  const close=()=>m.classList.add('hidden'); $('#x').onclick=close; m.onclick=e=>{if(e.target===m)close()};
  const box=$('#apply');
  const existingApps=getApplications();
  if(!me){ box.innerHTML='<p style="margin-bottom:12px">Log in as a job seeker to apply.</p><a href="#/login" id="go" class="btn">Log in to apply</a>'; $('#go').onclick=close; }
  else if(me.role!=='seeker') box.innerHTML='<p class="muted">Only job seeker accounts can apply.</p>';
  else if(existingApps.some(a=>a.jobId===id)) box.innerHTML='<p class="link">You already applied to this job.</p>';
  else{
    box.innerHTML=`<p class="lbl">Applying as</p><p class="muted" style="margin-bottom:12px">${esc(me.name)} · ${esc(me.email)}</p>
      <label class="lbl" for="note">Cover note (optional)</label>
      <textarea id="note" rows="3" maxlength="500" class="field" placeholder="Tell them why you're a good fit"></textarea>
      <label class="lbl" for="resume" style="margin-top:16px">Resume (PDF, max 1 MB)</label>
      <input id="resume" type="file" class="field" accept=".pdf,application/pdf" required>
      <p class="muted" style="margin-top:6px">Your resume and application details will be sent securely to the Hire server for recruiter review.</p>
      <button id="sub" class="btn" style="margin-top:16px">Submit application</button>`;
    $('#sub').onclick=async()=>{
      const file=$('#resume').files[0];
      if(!file)return toast('Please attach your resume PDF','err');
      if(!file.name.toLowerCase().endsWith('.pdf')||file.size>1024*1024)return toast('Choose a PDF resume under 1 MB','err');
      const button=$('#sub'); button.disabled=true;
      try{
        const formData=new FormData();
        formData.append('job_id',String(id));formData.append('note',$('#note').value.trim());formData.append('resume',file);
        const result=await api('/api/applications/',{method:'POST',body:formData});
        APPLICATIONS=[result.application,...APPLICATIONS];toast('Application submitted!');close();
      }catch(error){toast(error.message,'err')}
      finally{if($('#sub'))$('#sub').disabled=false}
    };
  }
}

/* ================= Pages ================= */
function home(){
  $('#app').innerHTML=`
  <section class="hero" id="hero">
    <div class="hero-slider"><div class="slide-track"></div><div class="dots">${BANNERS.map(()=>'<i></i>').join('')}</div></div>
    <div class="container hero-content">
      <div class="hero-panel">
        <h1>Find your next role.</h1>
        <p>Explore jobs and apply in one place.</p>
        <form id="hs" class="search-box">
          <input id="hq" placeholder="Job title, skill or company" aria-label="Search jobs">
          <button class="btn">Search jobs</button>
        </form>
      </div>
    </div>
  </section>
  <section class="container section">
    <h2>Browse by category</h2>
    <div class="grid g4 cats">${CATS.map(c=>`<a href="#/jobs" data-cat="${c}" class="cat">${c}<small>${JOBS.filter(j=>j.cat===c).length} open roles</small></a>`).join('')}</div>
    <h2 style="margin-top:48px">Latest jobs</h2>
    <div class="grid g3">${JOBS.slice(0,3).map(jobCard).join('')}</div>
  </section>`;
  startSlider($('#hero'));
  $('#hs').onsubmit=e=>{e.preventDefault();filters=defaultFilters();filters.q=$('#hq').value.trim();location.hash='#/jobs'};
  document.querySelectorAll('[data-cat]').forEach(a=>a.onclick=()=>{filters=defaultFilters();filters.cat=a.dataset.cat});
  bindJobs();
}

function jobs(){
  const sel=(id,label,opts,val)=>`<label class="lbl" for="${id}">${label}</label>
    <select id="${id}" class="field"><option value="">All</option>${opts.map(o=>`<option ${o===val?'selected':''}>${o}</option>`).join('')}</select>`;
  $('#app').innerHTML=`<div class="container layout">
    <aside class="filters"><h2>Filters</h2>
      ${sel('fc','Category',CATS,filters.cat)}${sel('fl','Location',LOCS,filters.loc)}${sel('ft','Job type',TYPES,filters.type)}
      <label class="lbl" for="fs">Salary up to <span id="sv">₹${filters.maxSal}</span> LPA</label>
      <input id="fs" type="range" min="2" max="20" value="${filters.maxSal}">
      <button id="clr" class="link" style="margin-top:16px;font-size:.85rem">Clear filters</button>
    </aside>
    <section>
      <div class="toolbar">
        <input id="q" class="field" value="${esc(filters.q)}" placeholder="Search by title, skill or company" aria-label="Search jobs">
        <select id="so" class="field" aria-label="Sort"><option value="new">Newest first</option><option value="sal">Highest salary</option></select>
      </div>
      <p id="count" class="muted" style="margin-bottom:12px"></p>
      <div id="list" class="grid g2">${skeletons(4)}</div>
    </section></div>`;
  $('#so').value=filters.sort;
  const draw=()=>{
    const q=filters.q.toLowerCase();
    const r=JOBS.filter(j=>(!q||[j.title,j.company,...j.skills].join(' ').toLowerCase().includes(q))
      &&(!filters.cat||j.cat===filters.cat)&&(!filters.loc||j.loc===filters.loc)&&(!filters.type||j.type===filters.type)&&j.min<=filters.maxSal);
    r.sort((a,b)=>filters.sort==='sal'?b.max-a.max:a.days-b.days);
    $('#count').textContent=`${r.length} job${r.length===1?'':'s'} found`;
    $('#list').innerHTML=r.length?r.map(jobCard).join(''):`<div class="empty">
      <svg width="64" height="64" viewBox="0 0 64 64" fill="none" stroke="#5AA9E6" stroke-width="3"><circle cx="28" cy="28" r="16"/><path d="M40 40l14 14M22 28h12"/></svg>
      <h3 style="margin-top:8px">No jobs found</h3><p class="muted">Try a different keyword or clear a filter.</p></div>`;
    bindJobs();
  };
  draw();
  const on=(id,k,ev)=>$(id).addEventListener(ev||'change',e=>{filters[k]=e.target.value;draw()});
  on('#fc','cat');on('#fl','loc');on('#ft','type');on('#so','sort');on('#q','q','input');
  $('#fs').addEventListener('input',e=>{filters.maxSal=+e.target.value;$('#sv').textContent='₹'+e.target.value;draw()});
  $('#clr').onclick=()=>{filters=defaultFilters();jobs()};
}

/* ---------- Auth ---------- */
const emailOk=v=>/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v);
function setErr(id,msg){$('#'+id).classList.toggle('bad',!!msg);document.querySelector(`[data-for="${id}"]`).textContent=msg||'';return !msg}
const authShell=(title,sub,body)=>{$('#app').innerHTML=`<div class="auth"><div class="authbox"><h1>${title}</h1><p class="sub">${sub}</p>${body}</div></div>`};
const errP=id=>`<p class="err" data-for="${id}"></p>`;
const pwField=(id,label)=>`<label class="lbl" for="${id}">${label}</label>
  <div class="pw"><input id="${id}" type="password" class="field" autocomplete="${id==='pw'?'current-password':'new-password'}">
  <button type="button" data-eye="${id}">Show</button></div>${errP(id)}`;
const wireEyes=()=>document.querySelectorAll('[data-eye]').forEach(b=>b.onclick=()=>{
  const i=$('#'+b.dataset.eye),s=i.type==='password'; i.type=s?'text':'password'; b.textContent=s?'Hide':'Show'});

function login(){
  authShell('Welcome back','Log in to continue to Hire.',`<form id="f" novalidate>
    <label class="lbl" for="em">Email</label><input id="em" type="email" class="field" autocomplete="email">${errP('em')}
    ${pwField('pw','Password')}
    <button class="btn full">Log in</button></form>
    <div class="demo"><b>Demo accounts</b><br>Recruiter: recruiter@hire.com / Recruit@123<br>Job seeker: seeker@hire.com / Seeker@123</div>
    <p class="center">New to Hire? <a class="link" href="#/register">Create an account</a></p>`);
  wireEyes();
  $('#f').onsubmit=async e=>{e.preventDefault();
    const em=$('#em').value.trim().toLowerCase(), pw=$('#pw').value;
    const a=setErr('em',emailOk(em)?'':'Enter a valid email address'), b=setErr('pw',pw?'':'Enter your password');
    if(!(a&&b))return;
    try{
      const {user}=await api('/api/login/',{method:'POST',body:{email:em,password:pw}});
      store.me=user;
      if(user.role==='admin'){location.assign('/django-admin/');return}
      toast('Welcome back, '+user.name.split(' ')[0]);location.hash=dash(user.role);
    }catch(error){toast(error.message,'err')}
  };
}

function register(){
  authShell('Create your account','Join Hire as a job seeker or recruiter.',`<form id="f" novalidate>
    <div class="roles" role="radiogroup" aria-label="Account type">
      <label><input type="radio" name="role" value="seeker" checked><span><b>Job seeker</b><small class="muted">I want to find jobs</small></span></label>
      <label><input type="radio" name="role" value="recruiter"><span><b>Recruiter</b><small class="muted">I want to hire</small></span></label>
    </div>
    <label class="lbl" for="nm">Full name</label><input id="nm" class="field" autocomplete="name">${errP('nm')}
    <div id="cw" class="hidden"><label class="lbl" for="co">Company name</label><input id="co" class="field">${errP('co')}</div>
    <label class="lbl" for="em">Email</label><input id="em" type="email" class="field" autocomplete="email">${errP('em')}
    ${pwField('pw','Password')}${pwField('pw2','Confirm password')}
    <p class="muted" style="margin:-4px 0 14px;font-size:.75rem">Use 8+ characters with a letter and a number.</p>
    <button class="btn full">Create account</button></form>
    <p class="center">Already have an account? <a class="link" href="#/login">Log in</a></p>`);
  wireEyes();
  const role=()=>document.querySelector('[name=role]:checked').value;
  document.querySelectorAll('[name=role]').forEach(r=>r.onchange=()=>$('#cw').classList.toggle('hidden',role()!=='recruiter'));
  $('#f').onsubmit=async e=>{e.preventDefault();
    const nm=$('#nm').value.trim(), em=$('#em').value.trim().toLowerCase(), pw=$('#pw').value, pw2=$('#pw2').value, co=$('#co').value.trim(), r=role();
    const ok=[setErr('nm',nm.length>=2?'':'Enter your full name'),
      setErr('em',emailOk(em)?'':'Enter a valid email address'),
      setErr('pw',/^(?=.*[A-Za-z])(?=.*\d).{8,}$/.test(pw)?'':'Use 8+ characters with a letter and a number'),
      setErr('pw2',pw2===pw?'':'Passwords do not match'),
      r==='recruiter'?setErr('co',co?'':'Enter your company name'):true].every(Boolean);
    if(!ok)return;
    try{
      const {user}=await api('/api/register/',{method:'POST',body:{name:nm,email:em,password:pw,role:r,company:co}});
      store.me=user;toast('Account created!');location.hash=dash(r);
    }catch(error){toast(error.message,'err')}
  };
}

async function profile(){
  const me=store.me;
  if(!me){toast('Log in to manage your profile','err');location.hash='#/login';return}
  if(me.role==='admin'){location.assign('/django-admin/');return}

  let user;
  try{
    ({user}=await api('/api/profile/'));
  }catch(error){
    toast(error.message,'err');
    return;
  }
  store.me=user;
  const isRecruiter=user.role==='recruiter';

  $('#app').innerHTML=`<div class="container section profile-page">
    <div class="profile-panel">
      <h1>My profile</h1>
      <p class="muted profile-intro">Keep your account details up to date.</p>
      <form id="profile-form" class="job-form profile-form" novalidate>
        <div>
          <label class="lbl" for="profile-name">Full name</label>
          <input id="profile-name" class="field" maxlength="150" autocomplete="name" value="${esc(user.name)}">
          ${errP('profile-name')}
        </div>
        <div>
          <label class="lbl" for="profile-email">Email</label>
          <input id="profile-email" class="field" type="email" maxlength="150" autocomplete="email" value="${esc(user.email)}">
          ${errP('profile-email')}
        </div>
        ${isRecruiter?`<div>
          <label class="lbl" for="profile-company">Company name</label>
          <input id="profile-company" class="field" maxlength="100" autocomplete="organization" value="${esc(user.company)}">
          ${errP('profile-company')}
        </div>`:''}
        <div>
          <label class="lbl" for="profile-password">New password <span class="muted">(optional)</span></label>
          <input id="profile-password" class="field" type="password" autocomplete="new-password">
          ${errP('profile-password')}
        </div>
        <div>
          <label class="lbl" for="profile-password-confirm">Confirm new password</label>
          <input id="profile-password-confirm" class="field" type="password" autocomplete="new-password">
          ${errP('profile-password-confirm')}
        </div>
        <p class="muted profile-password-note">Leave both password fields blank to keep your current password.</p>
        <div class="profile-actions">
          <button class="btn" type="submit">Save changes</button>
          <a class="link" href="${dash(user.role)}">Back to dashboard</a>
        </div>
      </form>
    </div>
  </div>`;

  $('#profile-form').onsubmit=async event=>{
    event.preventDefault();
    const name=$('#profile-name').value.trim();
    const email=$('#profile-email').value.trim().toLowerCase();
    const password=$('#profile-password').value;
    const confirmPassword=$('#profile-password-confirm').value;
    const company=isRecruiter?$('#profile-company').value.trim():'';
    const valid=[
      setErr('profile-name',name.length>=2?'':'Enter your full name.'),
      setErr('profile-email',emailOk(email)?'':'Enter a valid email address.'),
      isRecruiter?setErr('profile-company',company?'':'Enter your company name.'):true,
      setErr('profile-password',!password||/^(?=.*[A-Za-z])(?=.*\d).{8,}$/.test(password)?'':'Use at least 8 characters with a letter and a number.'),
      setErr('profile-password-confirm',!password||confirmPassword===password?'':'Passwords do not match.'),
    ].every(Boolean);
    if(!valid)return;

    try{
      const result=await api('/api/profile/',{
        method:'PATCH',
        body:{name,email,company,password},
      });
      store.me=result.user;
      try{
        const jobs=await api('/api/jobs/');
        JOBS=jobs.jobs;
      }catch(error){
        toast(`Profile saved, but jobs could not refresh: ${error.message}`,'err');
        profile();
        return;
      }
      toast('Profile saved successfully.');
      profile();
    }catch(error){
      toast(error.message,'err');
    }
  };
}

/* ---------- Dashboards (protected by role) ---------- */
const stat=(l,v)=>`<div class="stat"><span class="muted">${l}</span><b>${v}</b></div>`;
async function dashboard(role,manageJobs){
  const me=store.me;
  if(!me){toast('Log in to continue','err');return location.hash='#/login'}
  if(!['seeker','recruiter'].includes(me.role)){location.replace('/django-admin/');return}
  if(me.role!==role)return location.hash=dash(me.role);
  try{
    const result=await api('/api/applications/');
    APPLICATIONS=result.applications;
  }catch(error){toast(error.message,'err');return}
  const applications=getApplications();
  const company=me.company||'Your company';
  const myJobs=role==='recruiter'?JOBS.filter(j=>j.company===company):[];
  const myApplications=role==='seeker'?applications:[];
  const seekerApplications=myApplications.filter(a=>a.job);
  const companyApplications=role==='recruiter'?applications:[];
  const statusOf=a=>APP_STATUSES.includes(a.status)?a.status:'Applied';
  const shortlistedApplications=companyApplications.filter(a=>statusOf(a)==='Shortlisted');
  const interviewApplications=companyApplications.filter(a=>statusOf(a)==='Interview');
  const cfg={
    seeker:[['Jobs applied',seekerApplications.length],['Shortlisted',myApplications.filter(a=>statusOf(a)==='Shortlisted').length],['Saved jobs',0],['Profile complete','40%']],
    recruiter:[['Active job posts',myJobs.length],['Total applicants',companyApplications.length],['Shortlisted',companyApplications.filter(a=>statusOf(a)==='Shortlisted').length],['Interviews',companyApplications.filter(a=>statusOf(a)==='Interview').length]]
  }[role];
  const note={seeker:'Your applications, interview plans and uploaded resumes are stored by the Hire server for recruiter review.',
    recruiter:manageJobs?'Applicant details and resumes are stored securely by Hire. Update application status or plan interviews to notify candidates by email.':'Use Manage jobs to publish roles and review applicants.'}[role];
  $('#app').innerHTML=`<div class="container section"><h1>${role==='recruiter'&&manageJobs?'Job posting & management':`Hi, ${esc(me.name.split(' ')[0])}`}</h1>
    <p class="muted" style="margin:4px 0 24px">${role==='recruiter'&&manageJobs?'Manage your open roles and applicants':`${role} dashboard`}</p>
    <div class="grid g4">${cfg.map(c=>stat(...c)).join('')}</div>
    ${role==='seeker'?`<section class="recruiter-jobs">
      <div class="section-heading"><div><h2>Application status</h2><p class="muted">Track updates from companies you applied to</p></div></div>
      <div class="grid g2">${seekerApplications.length?[
        ...seekerApplications.map(a=>`<article class="card application-card">
          <div class="card-top"><div class="avatar">${esc(a.job.company[0])}</div><div><h3>${esc(a.job.title)}</h3><p class="muted">${esc(a.job.company)}</p></div></div>
          <div class="application-meta"><span class="status status-${statusOf(a).toLowerCase().replace(' ','-')}">${esc(statusOf(a))}</span><span class="muted">Applied ${esc(applicationDate(a.appliedAt))}</span></div>
          ${a.note?`<p class="muted">Your note: ${esc(a.note)}</p>`:''}
          ${statusOf(a)==='Interview'&&a.interview?`<div class="interview-details"><p class="lbl">Interview scheduled</p><p>${esc(applicationDate(a.interview.date))} · ${esc(a.interview.time)}</p>
            <p>${esc(a.interview.mode)} · ${esc(a.interview.details)}</p>${a.interview.notes?`<p class="muted">${esc(a.interview.notes)}</p>`:''}
            <p class="muted">${a.interview.notificationSent?'Email notice sent to your registered email.':'Email notice has not been confirmed.'}</p></div>`:''}
        </article>`),
      ].join(''):'<div class="empty"><h3>No applications yet</h3><p class="muted">Jobs you apply to will appear here with their latest status.</p></div>'}</div>
    </section>`:''}
    ${role==='recruiter'&&manageJobs?`<section class="recruiter-jobs">
      <div class="section-heading"><div><h2>Your open job posts</h2><p class="muted">${esc(company)}</p></div>
        <button id="add-job" class="btn">＋ Add job</button></div>
      <div class="grid g2">${myJobs.length?myJobs.map(jobCard).join(''):'<div class="empty"><h3>No open job posts yet</h3><p class="muted">Add your first role to start hiring.</p></div>'}</div>
      <div class="section-heading applicant-heading"><div><h2>User management</h2><p class="muted">Review applicants for your roles, view their resumes and update application status</p></div></div>
      <div class="grid g2">${companyApplications.length?companyApplications.map(a=>{
        const job=myJobs.find(j=>j.id===a.jobId), status=statusOf(a);
        return `<article class="card applicant-card">
          <div class="card-top"><div class="avatar">${esc((a.seekerName||'Applicant')[0])}</div><div><h3>${esc(a.seekerName||'Applicant')}</h3>
            <p class="muted">${esc(a.seekerEmail||'')}</p><p class="muted">Applied for ${esc(job.title)}</p></div></div>
          ${a.note?`<div><p class="lbl">Cover note</p><p>${esc(a.note)}</p></div>`:'<p class="muted">No cover note provided.</p>'}
          <div class="applicant-actions">${a.resumeUrl?`<a class="link resume-link" href="${esc(a.resumeUrl)}" target="_blank" rel="noopener">View resume · ${esc(a.resumeName||'Resume.pdf')}</a>`:'<span class="muted">No resume attached</span>'}
            <label class="status-control"><span class="lbl">Application status</span><select class="field" data-application-status="${esc(a.id)}">
              ${APP_STATUSES.map(s=>`<option value="${s}" ${s===status?'selected':''}>${s}</option>`).join('')}
            </select></label>
            ${status!=='Shortlisted'&&status!=='Interview'?`<button class="btn" type="button" data-shortlist-app="${esc(a.id)}">Shortlist candidate</button>`:''}
          </div>
        </article>`;
      }).join(''):'<div class="empty"><h3>No applicants yet</h3><p class="muted">Applications to your job posts will appear here.</p></div>'}</div>
      <div class="section-heading applicant-heading"><div><h2>Shortlisted candidates</h2><p class="muted">Choose candidates to move forward to interviews</p></div></div>
      <div class="grid g2">${shortlistedApplications.length?shortlistedApplications.map(a=>{
        const job=myJobs.find(j=>j.id===a.jobId);
        return `<article class="card applicant-card">
          <div class="card-top"><div class="avatar">${esc((a.seekerName||'Applicant')[0])}</div><div><h3>${esc(a.seekerName||'Applicant')}</h3>
            <p class="muted">${esc(a.seekerEmail||'')}</p><p class="muted">For ${esc(job.title)}</p></div></div>
          ${a.note?`<p class="muted">${esc(a.note)}</p>`:''}
          ${a.resumeUrl?`<a class="link resume-link" href="${esc(a.resumeUrl)}" target="_blank" rel="noopener">View resume · ${esc(a.resumeName||'Resume.pdf')}</a>`:''}
          <button class="btn" type="button" data-plan-interview="${esc(a.id)}">${a.interview?'Update interview plan':'Plan interview'}</button>
        </article>`;
      }).join(''):'<div class="empty"><h3>No shortlisted candidates</h3><p class="muted">Use the shortlist action above to add candidates here.</p></div>'}</div>
      <div class="section-heading applicant-heading"><div><h2>Interview planning</h2><p class="muted">Scheduled interviews with shortlisted candidates</p></div></div>
      <div class="grid g2">${interviewApplications.length?interviewApplications.map(a=>{
        const job=myJobs.find(j=>j.id===a.jobId), plan=a.interview;
        return `<article class="card applicant-card">
          <div class="card-top"><div class="avatar">${esc((a.seekerName||'Applicant')[0])}</div><div><h3>${esc(a.seekerName||'Applicant')}</h3>
            <p class="muted">${esc(a.seekerEmail||'')}</p><p class="muted">For ${esc(job.title)}</p></div></div>
          ${plan?`<div class="interview-details"><p><b>${esc(applicationDate(plan.date))} · ${esc(plan.time)}</b></p>
            <p>${esc(plan.mode)} · ${esc(plan.details)}</p>${plan.notes?`<p class="muted">${esc(plan.notes)}</p>`:''}</div>`:'<p class="muted">Interview details have not been added yet.</p>'}
          ${a.resumeUrl?`<a class="link resume-link" href="${esc(a.resumeUrl)}" target="_blank" rel="noopener">View resume · ${esc(a.resumeName||'Resume.pdf')}</a>`:''}
          <button class="btn" type="button" data-plan-interview="${esc(a.id)}">${plan?'Edit interview':'Plan interview'}</button>
        </article>`;
      }).join(''):'<div class="empty"><h3>No interviews planned</h3><p class="muted">Shortlist a candidate and plan an interview to see it here.</p></div>'}</div>
    </section>`:''}
    <div class="panel"><p>${note}</p></div></div>`;
  if(role==='recruiter'&&manageJobs) $('#add-job').onclick=()=>openAddJob(company);
  document.querySelectorAll('[data-shortlist-app]').forEach(button=>button.onclick=()=>{
    updateApplicationStatus(button.dataset.shortlistApp,'Shortlisted');
  });
  document.querySelectorAll('[data-plan-interview]').forEach(button=>button.onclick=()=>{
    openInterviewPlanner(button.dataset.planInterview);
  });
  document.querySelectorAll('[data-application-status]').forEach(select=>select.onchange=()=>{
    const application=companyApplications.find(a=>String(a.id)===select.dataset.applicationStatus);
    if(!application)return toast('Application not found','err');
    if(select.value==='Interview'&&!application.interview){
      select.value=statusOf(application);
      if(statusOf(application)!=='Shortlisted'&&statusOf(application)!=='Interview')return toast('Shortlist this candidate before planning an interview','err');
      return openInterviewPlanner(application.id);
    }
    updateApplicationStatus(application.id,select.value);
  });
  bindJobs();
}

async function updateApplicationStatus(applicationId,status){
  if(!APP_STATUSES.includes(status))return toast('Invalid application status','err');
  const application=getApplications().find(a=>String(a.id)===String(applicationId));
  if(!application)return toast('Application not found','err');
  if(application.status===status)return;
  try{
    const result=await api(`/api/applications/${applicationId}/status/`,{method:'POST',body:{status}});
    APPLICATIONS=APPLICATIONS.map(a=>String(a.id)===String(applicationId)?result.application:a);
    toast('Application status updated');dashboard('recruiter',true);
  }catch(error){toast(error.message,'err')}
}

function openInterviewPlanner(applicationId){
  const me=store.me, applications=getApplications();
  const application=applications.find(a=>String(a.id)===String(applicationId));
  if(!me||me.role!=='recruiter')return toast('Log in as a recruiter to plan interviews','err');
  if(!application)return toast('Application not found','err');
  if(application.status!=='Shortlisted'&&application.status!=='Interview')return toast('Shortlist this candidate before planning an interview','err');
  const company=me.company;
  const job=JOBS.find(j=>j.id===application.jobId);
  if(!job||job.company!==company)return toast('This applicant is not for your company','err');
  const plan=application.interview||{}, now=new Date();
  const today=[now.getFullYear(),String(now.getMonth()+1).padStart(2,'0'),String(now.getDate()).padStart(2,'0')].join('-');
  const date=typeof plan.date==='string'&&/^\d{4}-\d{2}-\d{2}$/.test(plan.date)&&plan.date>=today?plan.date:today;
  const m=$('#modal');
  m.innerHTML=`<div class="modal-box" role="dialog" aria-modal="true">
    <div class="modal-head"><div><h2>${plan.date?'Update interview':'Plan interview'}</h2>
      <p class="muted">${esc(application.seekerName||'Applicant')} · ${esc(application.seekerEmail||'')}</p>
      <p class="muted">${esc(job.title)} · ${esc(job.company)}</p></div>
      <button id="x" class="close" aria-label="Close">×</button></div>
    <form id="interview-form" class="job-form">
      <div class="job-form-grid">
        <div><label class="lbl" for="interview-date">Date</label><input id="interview-date" class="field" type="date" min="${today}" value="${esc(date)}" required></div>
        <div><label class="lbl" for="interview-time">Time</label><input id="interview-time" class="field" type="time" value="${esc(plan.time||'10:00')}" required></div>
        <div><label class="lbl" for="interview-mode">Interview mode</label><select id="interview-mode" class="field">
          <option ${plan.mode==='Online'?'selected':''}>Online</option><option ${plan.mode==='In person'?'selected':''}>In person</option>
        </select></div>
        <div><label id="interview-details-label" class="lbl" for="interview-details">${plan.mode==='In person'?'Venue / address':'Meeting link'}</label>
          <input id="interview-details" class="field" type="${plan.mode==='In person'?'text':'url'}" maxlength="300" value="${esc(plan.details||'')}"
            placeholder="${plan.mode==='In person'?'Enter interview location':'https://...'}" required></div>
      </div>
      <label class="lbl" for="interview-notes">Notes <span class="muted">(optional)</span></label>
      <textarea id="interview-notes" class="field" rows="3" maxlength="500" placeholder="Add any preparation details">${esc(plan.notes||'')}</textarea>
      <button class="btn" type="submit">Save interview plan</button>
    </form></div>`;
  m.classList.remove('hidden');
  const close=()=>m.classList.add('hidden');
  $('#x').onclick=close;
  m.onclick=e=>{if(e.target===m)close()};
  $('#interview-mode').onchange=()=>{
    const online=$('#interview-mode').value==='Online', details=$('#interview-details');
    $('#interview-details-label').textContent=online?'Meeting link':'Venue / address';
    details.type=online?'url':'text';
    details.placeholder=online?'https://...':'Enter interview location';
  };
  $('#interview-form').onsubmit=async e=>{
    e.preventDefault();
    const latest=getApplications(), current=latest.find(a=>String(a.id)===String(applicationId));
    if(!current)return toast('Application not found','err');
    if(current.status!=='Shortlisted'&&current.status!=='Interview')return toast('Only shortlisted candidates can be scheduled','err');
    const interview={date:$('#interview-date').value,time:$('#interview-time').value,mode:$('#interview-mode').value,
      details:$('#interview-details').value.trim(),notes:$('#interview-notes').value.trim()};
    const button=$('#interview-form button[type="submit"]');button.disabled=true;
    try{
      const result=await api(`/api/applications/${applicationId}/interview/`,{method:'POST',body:interview});
      APPLICATIONS=APPLICATIONS.map(a=>String(a.id)===String(applicationId)?result.application:a);
      toast(result.message,result.notificationSent?'':'err');close();dashboard('recruiter',true);
    }catch(error){toast(error.message,'err')}
    finally{if($('#interview-form button[type="submit"]'))$('#interview-form button[type="submit"]').disabled=false}
  };
}

function openAddJob(company){
  const m=$('#modal');
  m.innerHTML=`<div class="modal-box" role="dialog" aria-modal="true">
    <div class="modal-head"><div><h2>Add a job post</h2><p class="muted">${esc(company)}</p></div>
      <button id="x" class="close" aria-label="Close">×</button></div>
    <form id="job-form" class="job-form">
      <label class="lbl" for="job-title">Job title</label>
      <input id="job-title" class="field" maxlength="80" required placeholder="e.g. Product Designer">
      <div class="job-form-grid">
        <div><label class="lbl" for="job-category">Category</label><select id="job-category" class="field">${CATS.map(c=>`<option>${c}</option>`).join('')}</select></div>
        <div><label class="lbl" for="job-location">Location</label><select id="job-location" class="field">${LOCS.map(l=>`<option>${l}</option>`).join('')}</select></div>
        <div><label class="lbl" for="job-type">Job type</label><select id="job-type" class="field">${TYPES.map(t=>`<option>${t}</option>`).join('')}</select></div>
        <div class="salary-fields">
          <div><label class="lbl" for="job-min">Min salary (LPA)</label><input id="job-min" class="field" type="number" min="0" max="100" step="0.5" value="4" required></div>
          <div><label class="lbl" for="job-max">Max salary (LPA)</label><input id="job-max" class="field" type="number" min="0" max="100" step="0.5" value="8" required></div>
        </div>
      </div>
      <label class="lbl" for="job-skills">Skills <span class="muted">(comma separated)</span></label>
      <input id="job-skills" class="field" maxlength="200" placeholder="e.g. Figma, UX research">
      <label class="lbl" for="job-description">Description</label>
      <textarea id="job-description" class="field" rows="4" maxlength="1000" required placeholder="Describe the role and what the candidate will do"></textarea>
      <button class="btn" type="submit">Publish job</button>
    </form></div>`;
  m.classList.remove('hidden');
  const close=()=>m.classList.add('hidden');
  $('#x').onclick=close;
  m.onclick=e=>{if(e.target===m)close()};
  $('#job-form').onsubmit=async e=>{
    e.preventDefault();
    const min=Number($('#job-min').value), max=Number($('#job-max').value);
    if(min>max)return toast('Maximum salary must be at least the minimum salary','err');
    const title=$('#job-title').value.trim(), desc=$('#job-description').value.trim();
    if(!title||!desc)return toast('Enter a job title and description','err');
    const button=$('#job-form button[type="submit"]');button.disabled=true;
    try{
      const {job}=await api('/api/jobs/',{method:'POST',body:{title,cat:$('#job-category').value,loc:$('#job-location').value,
        type:$('#job-type').value,min,max,skills:$('#job-skills').value.split(',').map(s=>s.trim()).filter(Boolean),desc}});
      JOBS=[job,...JOBS];toast('Job post published!');close();dashboard('recruiter',true);
    }catch(error){toast(error.message,'err')}
    finally{if($('#job-form button[type="submit"]'))$('#job-form button[type="submit"]').disabled=false}
  };
}

/* ================= Router ================= */
function route(){
  clearInterval(sliderTimer);
  const h=(location.hash||'#/').slice(1);
  $('#modal').classList.add('hidden'); window.scrollTo(0,0); renderNav();
  ({'/':home,'/jobs':jobs,'/login':login,'/register':register,
    '/seeker':()=>dashboard('seeker'),'/recruiter':()=>dashboard('recruiter'),'/recruiter/jobs':()=>dashboard('recruiter',true),
    '/profile':profile}[h]||home)();
}
async function initialize(){
    try{
      const session=await api('/api/session/');
      store.me=session.user;
      if(store.me&&store.me.role==='admin'){location.replace('/django-admin/');return}
      const result=await api('/api/jobs/');
      JOBS=result.jobs;
      route();
    }catch(error){
      renderNav();
      $('#app').innerHTML=`<div class="container section"><div class="empty"><h1>Hire server unavailable</h1>
        <p class="muted" style="margin-top:12px">${esc(error.message)} Start Django using the setup instructions in backend/README.md, then reload this page.</p></div></div>`;
    }
}
addEventListener('hashchange',route); initialize();
