// Copy buttons
document.querySelectorAll(".cmd button").forEach(function(b){b.addEventListener("click",function(){
  var c=b.parentNode.querySelector("code"),say=function(t){b.textContent=t;setTimeout(function(){b.textContent="Copy"},1800)};
  var pick=function(){getSelection().selectAllChildren(c);say("Selected")};
  if(navigator.clipboard)navigator.clipboard.writeText(c.textContent).then(function(){say("Copied")},pick);else pick();
})});
// Point the download buttons at the newest release. If GitHub can't be reached, the links in the page still work.
fetch("https://api.github.com/repos/sclarady/sayitplayit/releases/latest").then(function(r){return r.ok?r.json():Promise.reject()}).then(function(r){
  var v=/^v?(\d+(?:\.\d+){1,3})$/.exec(r.tag_name),home="https://github.com/sclarady/sayitplayit/releases/download/";
  var find=function(end){return (r.assets||[]).map(function(a){return a.browser_download_url}).find(function(u){return u.startsWith(home)&&u.endsWith(end)})};
  var win=find("-Setup.exe"),deb=find("_all.deb");
  if(!v||!win||!deb)return;
  document.querySelectorAll("[data-get=win]").forEach(function(a){a.href=win});
  document.querySelectorAll("[data-get=deb]").forEach(function(a){a.href=deb});
  document.querySelectorAll("[data-version]").forEach(function(e){e.textContent=v[1]});
}).catch(function(){});
// The big play button on the game video
(function(){
  var v=document.querySelector("video"),b=document.querySelector(".play");
  b.hidden=false;v.controls=false;
  b.addEventListener("click",function(){v.controls=true;b.hidden=true;v.play().catch(function(){});v.focus()});
  v.addEventListener("ended",function(){v.controls=false;v.load();b.hidden=false});
})();
