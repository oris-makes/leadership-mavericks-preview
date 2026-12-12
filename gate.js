/* Preview password screen, loaded first on every page.
   Keeps casual visitors out of the design preview. It is NOT security: the repo and its files are public.
   Only a SHA-256 fingerprint of the password is stored here. To change the password, replace HASH with
   the new fingerprint (python -c "import hashlib;print(hashlib.sha256(b'NEW').hexdigest())").
   Pages opened from disk (file://) skip the screen. */
(function () {
  var HASH = '6f28eb0ad06367e80562b7e26ca298c0569237961826e2eedd38fe1b20996ac1';
  var KEY = 'lm-preview-pass';
  if (location.protocol === 'file:') return;
  try { if (localStorage.getItem(KEY) === HASH) return; } catch (e) {}
  if (!window.crypto || !crypto.subtle) return;

  var root = document.documentElement;
  root.classList.add('lm-locked');
  var css = document.createElement('style');
  css.textContent =
    'html.lm-locked{background:#1B181A}' +
    'html.lm-locked body{visibility:hidden;overflow:hidden}' +
    '#lm-gate{visibility:visible;position:fixed;inset:0;z-index:2147483647;display:flex;align-items:center;justify-content:center;padding:24px;box-sizing:border-box;background:#1B181A;color:#FFFFF4;font-family:Inter,system-ui,-apple-system,"Segoe UI",sans-serif}' +
    '#lm-gate form{width:100%;max-width:360px;display:flex;flex-direction:column;gap:16px}' +
    '#lm-gate p{margin:0}' +
    '#lm-gate .k{font-size:13px;font-weight:600;letter-spacing:.08em;color:#A9A497}' +
    '#lm-gate h1{margin:0;font-size:28px;line-height:1.15;font-weight:450;letter-spacing:-.02em}' +
    '#lm-gate input{min-height:52px;padding:0 18px;border-radius:999px;border:1px solid rgba(255,255,255,.35);background:transparent;color:#FFFFF4;font:inherit;font-size:16px;outline:none}' +
    '#lm-gate input:focus{border-color:#FC4E2B}' +
    '#lm-gate button{min-height:52px;border:0;border-radius:999px;background:#FC4E2B;color:#1B181A;font:inherit;font-size:15px;font-weight:600;cursor:pointer}' +
    '#lm-gate button:focus-visible{outline:2px solid #FFFFF4;outline-offset:2px}' +
    '#lm-gate .e{min-height:20px;font-size:14px;color:#FF8A70}';
  document.head ? document.head.appendChild(css) : root.appendChild(css);

  function sha(text) {
    return crypto.subtle.digest('SHA-256', new TextEncoder().encode(text)).then(function (buf) {
      return Array.prototype.map.call(new Uint8Array(buf), function (b) { return ('0' + b.toString(16)).slice(-2); }).join('');
    });
  }

  function show() {
    var gate = document.createElement('div');
    gate.id = 'lm-gate';
    gate.innerHTML =
      '<form novalidate>' +
      '<p class="k">LEADERSHIP MAVERICKS</p>' +
      '<h1>Design preview</h1>' +
      '<label for="lm-gate-pw" style="font-size:15px;color:#D8D5C9">Enter the password to view this page.</label>' +
      '<input id="lm-gate-pw" type="password" autocomplete="current-password" required>' +
      '<button type="submit">View preview</button>' +
      '<p class="e" role="alert" aria-live="polite"></p>' +
      '</form>';
    document.body.appendChild(gate);
    var input = gate.querySelector('input'), err = gate.querySelector('.e');
    input.focus();
    gate.querySelector('form').addEventListener('submit', function (e) {
      e.preventDefault();
      sha(input.value).then(function (h) {
        if (h === HASH) {
          try { localStorage.setItem(KEY, HASH); } catch (x) {}
          gate.remove();
          root.classList.remove('lm-locked');
          window.dispatchEvent(new Event('resize'));
        } else {
          err.textContent = 'That password isn’t right. Try again.';
          input.select();
        }
      });
    });
  }

  if (document.body) show();
  else document.addEventListener('DOMContentLoaded', show);
})();
