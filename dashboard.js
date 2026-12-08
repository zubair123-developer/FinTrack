(() => {
  const counter = document.querySelector("#balance-counter");
  if (!counter) return;
  const target = Number(counter.dataset.cents);
  const format = new Intl.NumberFormat("en-US", {minimumFractionDigits:2, maximumFractionDigits:2});
  const reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (counter.dataset.finished !== String(target)) {
    counter.dataset.finished = String(target);
    const start = performance.now();
    function frame(time) {
      if (!counter.isConnected || counter.dataset.finished !== String(target)) return;
      const progress = reduced ? 1 : Math.min(1, Math.max(0, (time-start)/1050));
      const eased = 1-Math.pow(1-progress,3);
      counter.textContent = format.format(Math.round(target*eased)/100);
      counter.style.color = progress === 1 ? "" : "hsl("+ (210-45*eased) +" 84% 76%)";
      if (progress < 1) requestAnimationFrame(frame);
    }
    frame(start);
  }
  const cards = Array.from(document.querySelectorAll(".metric-tile"));
  const detail = document.querySelector(".metric-detail");
  const explanations = ["Total income recorded in the selected period.","Total expenses recorded in the selected period.","Income left after expenses, with a minimum of zero.","Savings divided by income for the selected period."];
  cards.forEach((card,index) => {
    card.onpointermove = event => {
      const rect = card.getBoundingClientRect();
      card.style.setProperty("--x",(event.clientX-rect.left)+"px");
      card.style.setProperty("--y",(event.clientY-rect.top)+"px");
    };
    card.onclick = () => {
      const active = card.getAttribute("aria-pressed") !== "true";
      cards.forEach(other => other.setAttribute("aria-pressed", String(active && other===card)));
      detail.textContent = active ? explanations[index] : "";
    };
  });
})();
