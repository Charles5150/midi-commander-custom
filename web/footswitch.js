// A switch of the pedal drawn on the page: down while the pointer or a key is
// on it, and let go with it, or by letGo() when the page is drawn again or left
// and the button would never see the finger lift.

const held = new Set();     // what lets go each one that is down

export function footswitch(btn, press) {
  const down = (e) => {
    e.preventDefault();
    if (btn.classList.contains("down")) return;
    btn.classList.add("down");
    held.add(up);
    press(true);
  };
  const up = () => {
    if (!btn.classList.contains("down")) return;
    btn.classList.remove("down");
    held.delete(up);
    press(false);
  };
  btn.addEventListener("pointerdown", down);
  for (const lift of ["pointerup", "pointerleave", "pointercancel", "blur"]) btn.addEventListener(lift, up);
  // From the keyboard, Space or Enter held is the foot held
  const key = (e) => e.key === " " || e.key === "Enter";
  btn.addEventListener("keydown", (e) => { if (key(e)) down(e); });
  btn.addEventListener("keyup", (e) => { if (key(e)) { e.preventDefault(); up(); } });
}

export function letGo() {
  held.forEach((up) => up());
}
