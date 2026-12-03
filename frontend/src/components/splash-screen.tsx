import { RentalLogo } from "@/components/rental-logo";

const STORAGE_KEY = "rental-splash-shown";

const STYLES = `
#app-splash{position:fixed;inset:0;z-index:9999;display:flex;align-items:center;justify-content:center;animation:rs-out .35s ease-in 1.35s forwards}
#app-splash svg{width:min(62vw,340px);height:auto;overflow:visible}
#app-splash .logo-key,#app-splash .logo-text{transform-box:fill-box;opacity:0}
#app-splash .logo-key{transform-origin:50% 35%;animation:rs-key .7s cubic-bezier(.22,1.4,.36,1) .1s forwards}
#app-splash .logo-text{animation:rs-text .55s cubic-bezier(.2,.8,.2,1) .4s forwards}
@keyframes rs-key{from{opacity:0;transform:scale(.4) rotate(-35deg)}to{opacity:1;transform:none}}
@keyframes rs-text{from{opacity:0;transform:translateX(-140px)}to{opacity:1;transform:none}}
@keyframes rs-out{to{opacity:0;visibility:hidden}}
@media (prefers-reduced-motion:reduce){
#app-splash{animation-delay:.6s;animation-duration:.2s}
#app-splash .logo-key,#app-splash .logo-text{animation:none;opacity:1}
}
`;

// Runs while the page is parsed, before the first paint: if the splash was
// already shown in this browser session, hide it so it does not flash again.
const SKIP_SCRIPT = `
try {
  var splash = document.getElementById("app-splash");
  if (sessionStorage.getItem("${STORAGE_KEY}")) {
    splash.style.display = "none";
  } else {
    sessionStorage.setItem("${STORAGE_KEY}", "1");
  }
} catch (e) {}
`;

// Short logo animation shown once per browser session. It hides itself with
// CSS only, so it never blocks the app if JavaScript fails.
export function SplashScreen() {
  return (
    <>
      <style dangerouslySetInnerHTML={{ __html: STYLES }} />
      <div
        id="app-splash"
        dir="ltr"
        aria-hidden="true"
        className="bg-background text-primary"
        suppressHydrationWarning
      >
        <RentalLogo />
      </div>
      <script dangerouslySetInnerHTML={{ __html: SKIP_SCRIPT }} />
    </>
  );
}
