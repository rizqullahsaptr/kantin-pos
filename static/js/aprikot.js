(() => {
  const reduced = matchMedia("(prefers-reduced-motion: reduce)");
  const reel = document.querySelector(".uas-welcome");
  if (reel && window.gsap) {
    const slides = [
      ["Nasi Ayam","Ayam goreng, sambal, dan timun."],
      ["Nasi Goreng","Telur ceplok di atas nasi goreng."],
      ["Mie Goreng","Mie goreng dengan sayur dan daun bawang."],
      ["Es Teh","Teh dingin dengan es batu."],
    ];
    const base = reel.querySelector(".uas-photo");
    const next = reel.querySelector("[data-next-photo]");
    const title = reel.querySelector("[data-food-title]");
    const caption = reel.querySelector("[data-food-copy]");
    let current = 0;
    let timer;
    let fade;
    function schedule() {
      clearTimeout(timer);
      if (reduced.matches || document.hidden) return;
      timer = setTimeout(() => {
        current = (current + 1) % slides.length;
        next.dataset.food = current;
        title.textContent = slides[current][0];
        caption.textContent = slides[current][1];
        fade = gsap.fromTo(next,{opacity:0},{opacity:1,duration:.75,ease:"sine.inOut",onComplete(){
          base.dataset.food = current;
          next.style.opacity = "0";
          fade = null;
        }});
        schedule();
      },4000);
    }
    reduced.addEventListener("change",() => { if (reduced.matches) fade?.progress(1); schedule(); });
    document.addEventListener("visibilitychange",schedule);
    schedule();
  }

  const track = document.querySelector(".uas-track");
  if(track){
    const inner = track.querySelector(".uas-track-body");
    const slides = Array.from(inner.querySelectorAll(".uas-tile"));
    const filters = document.querySelectorAll("[data-filter]");
    const [left,right] = document.querySelectorAll("[data-shift]");
    let lenis;
    let frame, lastFrame, lastScroll, velocity, ripple;
    let previousX = track.scrollLeft;
    const clamp = (value, min, max) => Math.min(Math.max(value, min), max);
    const limit = () => Math.max(0,track.scrollWidth-track.clientWidth);
    const buttons = () => {
      left.disabled = track.scrollLeft <= 1;
      right.disabled = track.scrollLeft >= limit()-1;
    };
    function paint(){
      const x = track.scrollLeft;
      const center = x + track.clientWidth/2;
      for(const [index, card] of slides.entries()){
        if(card.hidden) continue;
        const distance = clamp((card.offsetLeft + card.offsetWidth/2 - center)/(track.clientWidth*.55),-1,1);
        const wave = ripple*Math.sin(index*1.48+x/165);
        card.style.setProperty("--uas-turn",(-distance*3+wave*.35)+"deg");
        card.style.setProperty("--uas-yaw",(-distance*9+wave*.63)+"deg");
        card.style.setProperty("--uas-lift",(Math.abs(distance)*8+wave*1.35)+"px");
        card.style.setProperty("--uas-depth",(14-Math.abs(distance)*26+wave*.44)+"px");
      }
    }
    function tick(time){
      frame = 0;
      const elapsed = lastFrame ? clamp(time-lastFrame,1,40) : 16;
      lastFrame = time;
      const target = time-lastScroll<48 ? clamp(velocity*18,-22,22) : 0;
      ripple += (target-ripple)*(1-Math.exp(-elapsed/95));
      if(Math.abs(ripple)<.04) ripple = 0;
      paint();
      if(ripple || target) frame = requestAnimationFrame(tick);
      else lastFrame = 0;
    }
    function refresh(){
      buttons();
      if(!reduced.matches && track.clientWidth) paint();
    }
    function setup(){
      lenis?.destroy();
      lenis = null;
      cancelAnimationFrame(frame || 0);
      frame = lastFrame = velocity = ripple = 0;
      previousX = track.scrollLeft;
      lastScroll = performance.now();
      if(window.Lenis && !reduced.matches){
        lenis = new Lenis({wrapper:track,content:inner,orientation:"horizontal",gestureOrientation:"both",
          lerp:.12,autoRaf:true,syncTouch:false,
          virtualScroll({deltaX,deltaY,event}){
            const delta = Math.abs(deltaX)>Math.abs(deltaY)?deltaX:deltaY;
            return !event.ctrlKey && (delta>0 ? track.scrollLeft<limit()-1 : track.scrollLeft>1);
          }
        });
      }
      refresh();
    }
    for(const control of [left,right]) control.addEventListener("click",()=>{
      const amount = Number(control.dataset.shift) * Math.min(track.clientWidth*.7,305);
      if(lenis) lenis.scrollTo(Math.max(0,Math.min(limit(),lenis.targetScroll+amount)));
      else track.scrollLeft += amount;
    });
    for(const filter of filters) filter.addEventListener("click",()=>{
      for(const option of filters) option.setAttribute("aria-pressed",String(option===filter));
      for(const slide of slides) slide.hidden = !!filter.dataset.filter && slide.dataset.category !== filter.dataset.filter;
      track.scrollLeft = 0;
      if(lenis){lenis.resize();lenis.scrollTo(0,{immediate:true,force:true});}
      previousX = track.scrollLeft;
      velocity = ripple = 0;
      refresh();
    });
    track.addEventListener("scroll",()=>{
      buttons();
      if(reduced.matches) return;
      const now = performance.now();
      velocity = (track.scrollLeft-previousX)/clamp(now-lastScroll,10,48);
      previousX = track.scrollLeft;
      lastScroll = now;
      if(!frame) frame = requestAnimationFrame(tick);
    },{passive:true});
    new ResizeObserver(refresh).observe(track);
    reduced.addEventListener("change",setup);
    setup();
  }

  const dashboard=document.querySelector('[data-page="dashboard"]');
  if(dashboard && window.gsap && !reduced.matches){
    const motion=gsap.timeline();
    motion.fromTo(dashboard.querySelectorAll(".kpi,.uas-dash-grid .card"),
      {y:7,opacity:.72},{y:0,opacity:1,duration:.22,stagger:.025,clearProps:"transform,opacity"},0);
    const bars=dashboard.querySelectorAll("[data-chart-bar],[data-rank-bar]");
    if(bars.length) motion.fromTo(bars,{"--plot-scale":0},
      {"--plot-scale":1,duration:.26,ease:"power2.out",stagger:.02,clearProps:"--plot-scale"},.025);
    reduced.addEventListener("change",()=>{if(reduced.matches) motion.revert();});
  }
  document.querySelector("[data-print-receipt]")?.addEventListener("click",()=>window.print());
})();
