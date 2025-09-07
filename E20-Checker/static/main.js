// main.js - handles dropdowns, talking car, confetti, speech
document.addEventListener("DOMContentLoaded", () => {
  // ------------- brand->model population -------------
  const brandSelect = document.getElementById("brandSelect");
  const modelSelect = document.getElementById("modelSelect");
  const raw = document.getElementById("models-data")?.textContent || '{}';
  let modelsMap = {};
  try { modelsMap = JSON.parse(raw); } catch(e){ modelsMap = {}; }

  if (brandSelect && modelSelect) {
    brandSelect.addEventListener("change", () => {
      const brand = brandSelect.value;
      modelSelect.innerHTML = '<option value="">-- Select Model --</option>';
      const arr = modelsMap[brand.toLowerCase()] || modelsMap[brand] || [];
      arr.forEach(m => {
        const opt = document.createElement("option");
        opt.value = m;
        opt.textContent = m;
        modelSelect.appendChild(opt);
      });
    });
  }

  // ------------- talking car helpers -------------
  const car = document.getElementById("talking-car");
  const mouth = car?.querySelector(".mouth");
  const speechBubble = document.getElementById("speechBubble");
  const playWelcomeBtn = document.getElementById("playWelcome");

  function mouthTalk(on){
    if(!mouth) return;
    if(on) mouth.style.transform = "scaleY(1.6)";
    else mouth.style.transform = "scaleY(1)";
  }

  function speak(text, opts = {}) {
    if(!("speechSynthesis" in window)) {
      // fallback: show text in bubble
      if(speechBubble) speechBubble.textContent = text;
      return;
    }
    const u = new SpeechSynthesisUtterance(text);
    u.lang = opts.lang || "en-US";
    u.rate = opts.rate || 1;
    u.pitch = opts.pitch || 1;

    u.onstart = () => {
      if(speechBubble) speechBubble.textContent = text;
      mouthTalk(true);
      // subtle bob animation start
      car?.classList.add("speaking");
    };
    u.onend = () => {
      mouthTalk(false);
      car?.classList.remove("speaking");
      setTimeout(()=> { if(speechBubble) speechBubble.textContent = ""; }, 1200);
    };
    speechSynthesis.cancel(); // stop previous
    speechSynthesis.speak(u);
  }

  if(playWelcomeBtn){
    playWelcomeBtn.addEventListener("click", ()=> {
      const welcome = "Welcome to the E20 checker app. Now let's check whether your car is E20 compliant or not.";
      speak(welcome, {rate:1, pitch:1});
    });
  }

  // auto play welcome once when page loads (muted browsers may block until user gesture)
  setTimeout(()=> {
    const welcome = "Welcome to the E20 checker app. Now let's check whether your car is E20 compliant or not.";
    // try to speak but many browsers require gesture; user can press Play Welcome button
    try { speak(welcome, {rate:1, pitch:1}); } catch(e){}
  }, 700);

  // ------------- on result page: speak result + confetti -------------
  // check if we are on result page by presence of speech-data or result-card
  const speechDataRaw = document.getElementById("speech-data")?.textContent || null;
  if(speechDataRaw){
    try{
      const sd = JSON.parse(speechDataRaw);
      const resultText = sd.resultText || "Here is the result.";
      // create small delay for visual load
      setTimeout(()=> {
        speak(resultText, {rate:1, pitch:1});
        // confetti if success (look for result-card.pass class)
        const rc = document.querySelector(".result-card");
        if(rc && rc.classList.contains("pass")){
          runConfetti();
        }
      }, 800);
    }catch(e){}
  }

  const speakBtn = document.getElementById("speakResult");
  if(speakBtn){
    speakBtn.addEventListener("click", ()=>{
      const sdRaw = document.getElementById("speech-data")?.textContent || null;
      if(sdRaw){
        try{
          const sd = JSON.parse(sdRaw);
          speak(sd.resultText || "Result displayed.");
        }catch(e){}
      }
    });
  }

  // ------------- confetti (small) -------------
  function runConfetti(){
    const canvas = document.createElement("canvas");
    canvas.className = "confetti-canvas";
    document.body.appendChild(canvas);
    canvas.width = window.innerWidth;
    canvas.height = window.innerHeight;
    const ctx = canvas.getContext("2d");
    const pieces = [];
    for(let i=0;i<120;i++){
      pieces.push({
        x: Math.random()*canvas.width,
        y: Math.random()*-canvas.height,
        w: 6 + Math.random()*10,
        h: 6 + Math.random()*10,
        color: `hsl(${Math.random()*360},70%,60%)`,
        speed: 2 + Math.random()*4,
        rot: Math.random()*360
      });
    }
    function draw(){
      ctx.clearRect(0,0,canvas.width,canvas.height);
      for(const p of pieces){
        ctx.save();
        ctx.translate(p.x,p.y);
        ctx.rotate(p.rot*Math.PI/180);
        ctx.fillStyle = p.color;
        ctx.fillRect(-p.w/2,-p.h/2,p.w,p.h);
        ctx.restore();
        p.y += p.speed;
        p.rot += 6;
        if(p.y > canvas.height + 50){
          p.y = -50;
          p.x = Math.random()*canvas.width;
        }
      }
      requestAnimationFrame(draw);
    }
    draw();
    // remove after 6s
    setTimeout(()=> {
      canvas.remove();
    }, 6000);
  }
});
