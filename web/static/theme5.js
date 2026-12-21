const systemTheme=matchMedia("(prefers-color-scheme:dark)");
function applyTheme(){
 let mode="auto",size="100";
 try{
  mode=localStorage.getItem("campus.theme")||localStorage.getItem("campusbot.theme")||mode;
  size=localStorage.getItem("campus.size")||size;
 }catch{}
 const root=document.documentElement;
 root.dataset.theme=["light","dark"].includes(mode)?mode:systemTheme.matches?"dark":"light";
 root.dataset.size=size;
}
applyTheme();
systemTheme.addEventListener?.("change",applyTheme);
window.addEventListener("storage",applyTheme);
