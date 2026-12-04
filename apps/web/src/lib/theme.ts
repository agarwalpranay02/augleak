export const THEME_KEY = "augleak-theme";

/** Runs before first paint (inlined in <head>): stored choice, else the system setting. */
export const THEME_SCRIPT = `(function(){try{var t=localStorage.getItem("${THEME_KEY}");if(t!=="light"&&t!=="dark"){t=matchMedia("(prefers-color-scheme: dark)").matches?"dark":"light"}document.documentElement.dataset.theme=t;var m=document.querySelector('meta[name="theme-color"]');if(m)m.setAttribute("content",t==="dark"?"#0e1113":"#e5e9e6")}catch(e){document.documentElement.dataset.theme="light"}})();`;

