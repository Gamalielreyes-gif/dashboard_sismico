const fmt=n=>Number(n).toLocaleString("es-MX");
let signalChart=null,mapInstance=null;
function activateView(id){
 document.querySelectorAll(".view").forEach(v=>v.classList.toggle("active-view",v.id===id));
 document.querySelectorAll(".nav").forEach(a=>a.classList.toggle("active",a.dataset.view===id));
 if(id==="inicio"&&mapInstance){setTimeout(()=>mapInstance.invalidateSize(),80)}
}
document.querySelectorAll(".nav").forEach(a=>a.addEventListener("click",e=>{e.preventDefault();activateView(a.dataset.view)}));
document.getElementById("globalSearch").addEventListener("input",e=>{const q=e.target.value.toLowerCase();if(q){activateView("historial");document.getElementById("historySearch").value=q;filterHistory(q)}});
document.getElementById("historySearch").addEventListener("input",e=>filterHistory(e.target.value.toLowerCase()));
function filterHistory(q){document.querySelectorAll(".history-card").forEach(c=>c.style.display=c.dataset.search.includes(q)?"":"none")}
async function loadDashboard(){
 try{
  const response=await fetch("./datos_sismicos_web.json",{cache:"no-store"});if(!response.ok)throw new Error("HTTP "+response.status);
  const j=await response.json(),m=j.metadatos,a=j.alerta,d=j.datos,p=a.pico_absoluto;
  document.getElementById("red").textContent=m.red;document.getElementById("estacion").textContent=m.estacion;document.getElementById("canal").textContent=m.canal;
  document.getElementById("status").textContent="JSON CONECTADO";
  document.getElementById("threshold").textContent=fmt(a.umbral);
  document.getElementById("peak").textContent=fmt(Math.abs(p.desviacion_respecto_a_base));
  document.getElementById("original").textContent=fmt(m.muestras_originales);document.getElementById("points").textContent=fmt(m.puntos_resultantes);
  document.getElementById("alertTitle").textContent=a.activada?"ALERTA SISMICA ACTIVADA":"SIN ALERTA SÍSMICA";
  document.getElementById("alertText").textContent=a.activada?"La desviación maxima supero el umbral configurado.":"La desviacion maxima no supero el umbral.";
  if(!a.activada){document.getElementById("alertBanner").classList.add("normal");document.querySelector(".alert-icon").textContent="✓"}
  document.getElementById("metadata").innerHTML=[
   ["Red / estacion / canal",`${m.red} / ${m.estacion} / ${m.canal}`],["Inicio UTC",m.inicio_utc],["Fin UTC",m.fin_utc],
   ["Reduccion",m.reduccion],["Muestras originales",fmt(m.muestras_originales)],["Puntos resultantes",fmt(m.puntos_resultantes)],
   ["Umbral configurado",fmt(a.umbral)+" cuentas"]
  ].map(x=>`<div class="meta-item"><small>${x[0]}</small><b>${x[1]??"No disponible"}</b></div>`).join("");
  document.getElementById("peakDetails").innerHTML=`Amplitud cruda: ${p.amplitud_cruda}<br>Desviacion respecto a base: ${p.desviacion_respecto_a_base}<br>Tiempo UTC: ${p.tiempo_utc}<br>Epoch: ${p.epoch}`;
  if(signalChart)signalChart.destroy();
  signalChart=new Chart(document.getElementById("signalChart"),{
    type:"line",data:{
      labels:d.iso8601.map(x=>x.slice(11,19)),datasets:[
   {
    label:"Maximo",data:d.maximo,borderColor:"#00df91",pointRadius:0,borderWidth:1.8,tension:.2
  },
   {
    label:"Minimo",data:d.minimo,borderColor:"#08d9e8",pointRadius:0,borderWidth:1.8,tension:.2
  }
]
},
   options:{responsive:true,maintainAspectRatio:false,interaction:{mode:"index",intersect:false},plugins:{legend:{labels:{color:"#dce6fa",boxWidth:12,font:{size:10}}}},scales:{x:{ticks:{color:"#94a3bd",maxTicksLimit:7,font:{size:9}},grid:{color:"#263252"}},y:{title:{display:true,text:"Amplitud (cuentas)",color:"#94a3bd"},ticks:{color:"#94a3bd",font:{size:9}},grid:{color:"#263252"}}}}});
 }catch(e){document.getElementById("status").textContent="ERROR JSON";document.getElementById("alertTitle").textContent="No se pudieron cargar los datos";document.getElementById("alertText").textContent="Verifica el archivo JSON y ejecuta el sitio desde un servidor local.";console.error(e)}
}
loadDashboard();
if(window.L){mapInstance=L.map("map").setView([32.5149,-117.0382],4);L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png",{attribution:"&copy; OpenStreetMap"}).addTo(mapInstance);L.marker([32.5149,-117.0382]).addTo(mapInstance).bindPopup("Tijuana · ubicación de referencia")}
