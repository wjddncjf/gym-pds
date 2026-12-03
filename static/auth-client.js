/* CSRF remains in memory; session cookie is HttpOnly and never read by JavaScript. */
(()=>{const nativeFetch=window.fetch.bind(window);let current;
const ready=nativeFetch('/api/auth/session').then(async r=>{if(!r.ok){location.replace('/login.html');throw Error('로그인이 필요합니다.');}current=await r.json();const name=document.querySelector('#accountName');if(name)name.textContent=current.username;return current;});
window.fetch=async(input,options={})=>{const url=new URL(typeof input==='string'?input:input.url,location.href);if(url.origin===location.origin&&url.pathname.startsWith('/api/')){const user=await ready;options={...options,headers:new Headers(options.headers)};if(options.method&&options.method.toUpperCase()!=='GET')options.headers.set('X-CSRF-Token',user.csrf);const response=await nativeFetch(input,options);if(response.status===401)location.replace('/login.html');return response;}return nativeFetch(input,options);};
window.addEventListener('pageshow',event=>{if(event.persisted)nativeFetch('/api/auth/session').then(r=>{if(!r.ok)location.replace('/login.html');});});
window.GymAuth={ready,async request(path,data){const r=await fetch('/api/'+path,data===undefined?{}:{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});const v=await r.json();if(!r.ok)throw Error(v.error||'요청에 실패했습니다.');return v;}};
document.querySelector('#signOut').onclick=async()=>{try{await GymAuth.request('auth/logout',{});location.replace('/login.html');}catch(e){alert(e.message);}};
})();
