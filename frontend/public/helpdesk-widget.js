/**
 * HelpDesk·ai — drop-in embeddable widget.
 * Usage on any e-commerce page:
 *   <script src= "https://YOUR-HOST/helpdesk-widget.js "
 *           data-token= "<JWT issued by your e-commerce backend or HelpDesk> "
 *           data-host= "https://YOUR-HELPDESK-API "
 *           defer></script>
 *
 * The token must be issued by HelpDesk·ai (POST /api/auth/login).
 * For seamless SSO from your e-commerce site, mint a HelpDesk JWT server-side
 * after your own login, and inject it as data-token here.
 */
(function () {
  const cur = document.currentScript;
  const HOST = (cur && cur.dataset.host) ||  " ";
  const TOKEN = (cur && cur.dataset.token) || localStorage.getItem( "hd_token ") ||  " ";

  if (!HOST) {
    console.warn( "[HelpDesk] data-host attribute missing ");
    return;
  }

  // Floating bubble
  const fab = document.createElement( "button ");
  fab.setAttribute( "data-testid ",  "helpdesk-fab ");
  fab.style.cssText =
     "position:fixed;bottom:24px;right:24px;width:60px;height:60px;border-radius:50%; " +
     "background:#0B0F14;color:#F5F2EB;display:flex;align-items:center;justify-content:center; " +
     "cursor:pointer;box-shadow:0 8px 24px -8px rgba(11,15,20,.25);border:none;z-index:2147483646; " +
     "font-family:Georgia,serif;font-size:24px; ";
  fab.innerHTML =  "✦ ";

  const panel = document.createElement( "div ");
  panel.style.cssText =
     "position:fixed;bottom:96px;right:24px;width:380px;height:560px;border-radius:18px; " +
     "background:#F5F2EB;box-shadow:0 24px 60px -10px rgba(11,15,20,.35);overflow:hidden; " +
     "z-index:2147483646;display:none;border:1px solid #E2DDD0; ";

  const iframe = document.createElement( "iframe ");
  iframe.style.cssText =  "width:100%;height:100%;border:0; ";
  iframe.src = HOST.replace(/ /api$/  " ") +  "/chat?embed=1 " + (TOKEN ?  "#token= " + TOKEN :  " ");
  panel.appendChild(iframe);

  fab.onclick = () => {
    panel.style.display = panel.style.display ===  "none " ?  "block " :  "none ";
  };

  document.body.appendChild(fab);
  document.body.appendChild(panel);
})();
