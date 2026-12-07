/* ZTE SMS Messenger — full-width HA sidebar panel; no external dependencies.
 * Delete SVG adapted from Streamline Freehand Color, via Iconify
 * streamline-freehand-color:email-action-delete-junk-1 — CC BY 4.0.
 * Original dark path color changed to currentColor for Home Assistant themes.
 * https://github.com/webalys-hq/streamline-vectors
 * https://creativecommons.org/licenses/by/4.0/
 */
const htmlEscape = (value) => String(value ?? "").replace(/[&<>"']/g, (c) => ({
  "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
})[c]);
const formatTime = (iso, dateOnly = false) => {
  const date = new Date(iso || "");
  if (!Number.isFinite(date.getTime())) return "—";
  try {
    return dateOnly
      ? new Intl.DateTimeFormat("ru-RU", { day: "numeric", month: "short" }).format(date)
      : new Intl.DateTimeFormat("ru-RU", { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" }).format(date);
  } catch (_) { return "—"; }
};
const canReply = (phone) => /^\+?[0-9]{3,20}$/.test(phone || "");

// Streamline Freehand Color (via Iconify), CC BY 4.0, adapted black fill -> currentColor.
// Author: Streamline; https://github.com/webalys-hq/streamline-vectors
// License: https://creativecommons.org/licenses/by/4.0/
const SMS_ICONS = Object.freeze({
  "pending": "<svg class=\"sms-icon sms-icon-pending\" viewBox=\"0 0 24 24\" width=\"24\" height=\"24\" aria-hidden=\"true\" focusable=\"false\" xmlns=\"http://www.w3.org/2000/svg\"><g fill=\"none\" fill-rule=\"evenodd\" clip-rule=\"evenodd\"><path fill=\"currentColor\" d=\"M14.075 14.49a4.85 4.85 0 0 0-.942 2.003a.31.31 0 1 0 .612.08a4.2 4.2 0 0 1 1.001-1.462a4.35 4.35 0 0 1 2.565-1.002a3.83 3.83 0 0 1 4.008 2.004a.35.35 0 0 0 .63-.29a4.63 4.63 0 0 0-7.874-1.333m8.295 5.98a.3.3 0 0 0-.36.231q-.127.317-.34.581a3.91 3.91 0 0 1-3.397 1.573a4.01 4.01 0 0 1-3.847-2.394l1.843.811a.31.31 0 0 0 .34-.51a20 20 0 0 0-2.063-1.523a1.3 1.3 0 0 0-1.002-.311c-.691.18-.46 1.052-1.202 2.885v.07c0 .18.12.271.28.321a.31.31 0 0 0 .32 0c.337-.466.616-.97.833-1.503a4.7 4.7 0 0 0 7.724 2.004c.45-.43 1.573-2.074.872-2.234\"/><path fill=\"currentColor\" d=\"M23.513 15.642c-.31-.22-.491.05-1.473 1.863l-2.214-1.132a.311.311 0 0 0-.37.491a15.4 15.4 0 0 0 2.514 2.004a.71.71 0 0 0 .811-.19c.09-.12.13-.17.642-1.844c.23-.651.6-1.022.09-1.192M11.1 14.64a41.6 41.6 0 0 0-6.222 0c-1.513.09-2.735.23-3.477.26a.35.35 0 0 0 0 .702a42.2 42.2 0 0 0 9.739-.3a.331.331 0 0 0-.04-.662\"/><path fill=\"#0c6fff\" d=\"M6.711 8.007a38 38 0 0 0-5.32 5.51a.388.388 0 0 0 .591.502c1.303-1.363 3.166-2.555 5.53-5.51c.201-.862.05-1.163-.8-.502\"/><path fill=\"currentColor\" d=\"M19.075.804C18.243-.008 3.465-.65.89 1.184a.92.92 0 0 0-.32.522C.079 3.469.199 12.796.44 14.46a.31.31 0 0 0 .61-.07c-.124-3.897.02-7.796.431-11.673c1.383 1.113 7.164 5.821 8.947 5.791c1.934-.05 8.135-6.732 8.236-6.251c.275 2.636.306 5.292.09 7.935a.352.352 0 1 0 .701.06c.14-1.553.732-8.346-.38-9.448M11.47 6.815c-1.102.681-1.002.712-2.004.18a91 91 0 0 1-7.804-4.999c-.06-.841 14.237-1.142 16.35-.47a41.4 41.4 0 0 1-6.542 5.25z\"/><path fill=\"#0c6fff\" d=\"M13.815 7.797c-1.072-.781-1.443-.651-.872.701c.67.844 1.433 1.61 2.274 2.285a.35.35 0 0 0 .531-.451a13 13 0 0 0-1.933-2.535\"/></g></svg>",
  "warning": "<svg class=\"sms-icon sms-icon-warning\" viewBox=\"0 0 24 24\" width=\"24\" height=\"24\" aria-hidden=\"true\" focusable=\"false\" xmlns=\"http://www.w3.org/2000/svg\"><g fill=\"none\" fill-rule=\"evenodd\" clip-rule=\"evenodd\"><path fill=\"currentColor\" d=\"M16.661 21.42a1.05 1.05 0 0 0 1.53-.06a1 1 0 0 0-.26-1.25c-.93-.49-2.11.46-1.27 1.31\"/><path fill=\"currentColor\" d=\"M23.254 21.22a29.4 29.4 0 0 0-2.881-6.633a9.4 9.4 0 0 0-1.08-1.481c-.16-.07-.64-.07-.45.44c.25.75.21 0 1.47 2.431a39 39 0 0 1 1.69 4.252c.15.43.461 1.251.24 1.661c-.45.86-1.72.91-2.69.95c-2.171.11-4.793.14-6.794-.75c-1.1-.48-.29-1.41.19-2.52c.78-1.822 3.912-7.304 5.003-6.874a.294.294 0 0 0 .23-.54c-1.75-.77-5.363 5.412-6.133 7.003c-.54 1.14-1.88 2.941.25 3.922c2.131.98 4.833 1 7.304.85c1.43-.1 2.891-.31 3.521-1.6a1.9 1.9 0 0 0 .13-1.111\"/><path fill=\"currentColor\" d=\"M18.002 16.668a13 13 0 0 0-.38-1.601c-.08-.13-.41-.23-.55.2c-.05.13-.15.77-.19.92a3.4 3.4 0 0 0 0 .71q.111.893.38 1.752c.6.36.74-1.251.74-1.981m-6.943-2.732c-1.271 0-2.532-.15-3.712-.14c-2.001 0-4.552.3-5.523.34a.34.34 0 0 0 0 .67c3.089.268 6.198.17 9.264-.29a.29.29 0 1 0-.03-.58\"/><path fill=\"#0c6fff\" d=\"M6.866 7.613a35 35 0 0 0-5.002 5.253a.334.334 0 0 0 .51.43a50 50 0 0 0 5.213-5.222c.41-.92.13-1.071-.72-.46\"/><path fill=\"currentColor\" d=\"M18.652.78c-.8-.8-14.867-1.39-17.308.35a.9.9 0 0 0-.31.5c-.46 1.691-.35 10.576-.12 12.136a.292.292 0 1 0 .58-.07a82 82 0 0 1 .41-11.105c1.3 1.05 6.843 5.543 8.514 5.513c1.49 0 6.733-4.943 7.774-6.223c.17.866.261 1.747.27 2.63c.14 4.743-.46 5.504.19 5.554a.33.33 0 0 0 .35-.31c.14-1.471.7-7.935-.35-8.975M11.41 6.453c-1.05.65-.92.67-1.931.18A78 78 0 0 1 2.074 1.9C4.195.84 16.241 1 17.672 1.45a39 39 0 0 1-6.263 5.002\"/><path fill=\"#0c6fff\" d=\"M13.66 7.453c-1.05-.57-1.41-.43-.83.66A14.5 14.5 0 0 0 15 10.266a.334.334 0 0 0 .51-.43a12 12 0 0 0-1.85-2.382\"/></g></svg>",
  "success": "<svg class=\"sms-icon sms-icon-success\" viewBox=\"0 0 24 24\" width=\"24\" height=\"24\" aria-hidden=\"true\" focusable=\"false\" xmlns=\"http://www.w3.org/2000/svg\"><g fill=\"none\"><path fill=\"#0c6fff\" d=\"M22.615 5.296a2.86 2.86 0 0 0 .84-2.29c-.26-2.67-4.451-2-7.011 2.63a.3.3 0 0 0 .1.41a.31.31 0 0 0 .46-.11c.8-1.27 2.52-3.14 4-3.43a1.6 1.6 0 0 1 1.22.06c.44.33.2 1.25-.12 1.71l-.75.73c-.07.12-.64.53-.3 1s1 0 1.61.7c1.09 1.21-1.77 1.89-1.69 2.7c0 .36.43.42.85.51c1.72.321-.62 3.151-3.3 3.481a.35.35 0 0 0-.3.37c.08.72 2.06-.1 2.65-.41a5.8 5.8 0 0 0 1.91-1.47a1.85 1.85 0 0 0-.11-2.68c2.03-1.36 1.5-3.3-.06-3.91m-17.132 7.79a6 6 0 0 1-2-.72c-.68-.38-1.671-1.14-1.841-1.92c-.28-1.36 1.21-.35 1.36-1.35a.65.65 0 0 0-.28-.57c-.18-.13-.66-.41-.69-.43a3 3 0 0 1-.7-.6a.88.88 0 0 1 .55-1.49c.22 0 .77 0 1.12-.32c.63-.791-1.24-1.071-1.37-2.681a.79.79 0 0 1 .23-.74a.84.84 0 0 1 .49-.15a4 4 0 0 1 2.53 1.07c.847.71 1.582 1.542 2.18 2.47a.29.29 0 0 0 .4.1a.3.3 0 0 0 .11-.41a11.6 11.6 0 0 0-2.18-2.75a5.5 5.5 0 0 0-2.11-1.27a3.9 3.9 0 0 0-1.13-.16a1.77 1.77 0 0 0-.88.29a1.7 1.7 0 0 0-.71 1.29a2.83 2.83 0 0 0 .84 2.26a2.3 2.3 0 0 0-.9.63a1.9 1.9 0 0 0-.5 1.2c-.011.42.115.83.36 1.17c.273.361.613.666 1 .9a1.44 1.44 0 0 0-.52.66a1.7 1.7 0 0 0-.07.901c.067.407.239.79.5 1.11a6.1 6.1 0 0 0 1.86 1.43a6.9 6.9 0 0 0 2.28.71a.34.34 0 0 0 .37-.3a.33.33 0 0 0-.3-.33m2.911 4.291a.3.3 0 0 0-.31.28c-.12.56-.27 1.1-.37 1.66a6 6 0 0 0-.1.72c0 .24 0 .48-.05.72v1.7a.34.34 0 0 0 .67.11c.15-.57.31-1.11.43-1.68c.05-.24.09-.48.12-.73a6 6 0 0 0 0-.73c0-.59-.07-1.15-.12-1.74a.29.29 0 0 0-.27-.31m3.721-.27a.301.301 0 0 0-.6-.05a10 10 0 0 0-.25 1.95q.01.562.08 1.12q.105.807.09 1.62a.34.34 0 0 0 .26.4a.35.35 0 0 0 .4-.27c.206-.647.317-1.32.33-2q.015-.577-.06-1.15c-.07-.53-.22-1.06-.25-1.62m3.8 2.11c-.11-.47-.27-.9-.4-1.36a.3.3 0 0 0-.527-.154a.3.3 0 0 0-.063.214a14 14 0 0 0-.08 1.43q.02.603.16 1.19c.1.46.23.9.34 1.36a.34.34 0 0 0 .36.31a.34.34 0 0 0 .31-.37q.037-.714 0-1.43q.022-.3 0-.6a4 4 0 0 0-.1-.59\"/><path fill=\"currentColor\" d=\"M16.814 7.556a1.85 1.85 0 0 0-.77-.2a36 36 0 0 0-4.381 0a19 19 0 0 0-4.541.65c-.3.14-.73.41-.73 1.76q.006 2.509.28 5.002a.74.74 0 0 0 .66.64c1.14 0 5.07-.11 7.441-.23c.78 0 1.4-.07 1.69-.1c.136-.012.269-.05.39-.11a1.15 1.15 0 0 0 .33-.73q.246-1.823.24-3.661c.014-.751-.05-1.502-.19-2.24a1.47 1.47 0 0 0-.42-.78m-1 .91a1.4 1.4 0 0 1 .31 0c-.6.32-1.89 1-3.051 1.54l-1.23.561c-.46.2-.55.29-1.07 0s-1-.59-1.51-1s-.96-.56-1.341-.89q.935-.143 1.88-.19a52 52 0 0 1 5.961-.02zm.37 5.542c0 .08-.11.09-.19.1c-1 .07-3.061.27-5.001.4c-2.44.16-3.371.2-3.651.21a.1.1 0 0 1-.11-.09a21 21 0 0 1-.1-2.43c0-1.14 0-2.391.1-3.091a23 23 0 0 0 2.19 1.94a4.5 4.5 0 0 0 1.65.91a4.7 4.7 0 0 0 1.93-.69a38 38 0 0 0 3.211-2.12c0 .24.05.51.07.81a30 30 0 0 1-.1 4.05\"/></g></svg>",
  "delete": "<svg class=\"sms-icon sms-icon-delete\" viewBox=\"0 0 24 24\" width=\"24\" height=\"24\" aria-hidden=\"true\" focusable=\"false\" xmlns=\"http://www.w3.org/2000/svg\"><g fill=\"none\"><path fill=\"currentColor\" d=\"M9.254 13.731c-1-.09-1.94-.2-2.881-.25H3.912c-1.26 0-2.271.12-2.871.13a.34.34 0 0 0-.35.36a.34.34 0 0 0 .3.3c.6.07 1.62.18 2.89.26h2.472c.93-.05 1.9-.16 2.881-.24a.31.31 0 0 0 .3-.3a.3.3 0 0 0-.28-.26M24 12.661a.88.88 0 0 0-.6-.59a10.2 10.2 0 0 0-2.511-.37a14 14 0 0 0-.33-1.601a1.5 1.5 0 0 0-.3-.64a1.3 1.3 0 0 0-.46-.18a8 8 0 0 0-1.001-.12c-.46 0-1-.09-1.44-.07a3 3 0 0 0-.731.11a1.36 1.36 0 0 0-.83.61a3.4 3.4 0 0 0-.35 1.16l-.1.63a1 1 0 0 1 0 .13c-1.691.11-2.942.24-3.002.72a1.4 1.4 0 0 0 0 .221c0 .47-.1 1.49-.07 2a.74.74 0 0 0 .1.36a.4.4 0 0 0 .29.181q.338.067.68.09c0 .54 0 1.81.06 2.23c.09 1.171.05 2.452.18 3.662q.083.83.31 1.631a1.18 1.18 0 0 0 .781.7a5.4 5.4 0 0 0 1.53.19l1.782-.1a13 13 0 0 1 1.39 0q.353-.012.7-.07a8.5 8.5 0 0 0 1.16-.23c.307-.114.584-.295.811-.53c.113-.126.195-.277.24-.44q.105-.358.12-.73l.22-2.641c.05-.75.11-1.591.14-2.411v-1.491q.26-.03.51-.1a.85.85 0 0 0 .69-.6V12.66zm-7.833-1.52q.115-.373.31-.71a.46.46 0 0 1 .37-.211a3 3 0 0 1 .5 0h2.291c.18 0 .5 1.44.5 1.44h-4.151zm5.832 5.411c-.07.81-.17 1.641-.26 2.381l-.38 2.471l-.12.56a.9.9 0 0 1-.42.24q-.495.118-1 .16l-2.051.06l-1.641.11a6 6 0 0 1-1 0a3 3 0 0 1-.34-.05v-.06a8.3 8.3 0 0 1-.27-1.45c-.2-1.19-.25-2.46-.421-3.611c0-.4-.14-1.55-.18-2.121c1.56.08 4.222.13 6.353 0c.69 0 1.32-.07 1.85-.12q-.03.73-.12 1.43m.88-2.58h-.54c-.85.11-2.12.19-3.471.27c-2 .11-4.062.2-5.252.19a7 7 0 0 1-.69-.08a.13.13 0 0 1 0-.06V12.64a19 19 0 0 1 4.071-.13c1.728.015 3.452.146 5.162.39c.27.05.57.07.75.11v.71z\"/><path fill=\"currentColor\" d=\"M16.817 17.033a.4.4 0 0 0 0-.11a.31.31 0 0 0-.28-.26a.53.53 0 0 0-.32.46a6.3 6.3 0 0 0 .07 2c.1.43.26.83.38 1.271a.333.333 0 0 0 .66-.07q.054-.675.02-1.35a7.4 7.4 0 0 0-.53-1.941m2.991-.24c-.1-.21-.25-.25-.34-.22a.23.23 0 0 0-.16.07c-.4.38-.38 1.22-.42 1.33c-.05.31-.11.63-.14.94c0 .49 0 1 .05 1.451a.34.34 0 0 0 .3.37a.34.34 0 0 0 .37-.29c.13-.47.29-.92.38-1.4c.06-.31.06-.63.09-.95c0-.07-.07-.891-.11-1.141c-.01-.08-.02-.14-.02-.16\"/><path fill=\"#0c6fff\" d=\"m6.103 7.569l-.76.56c-.29.23-.59.48-.87.73c-.281.25-.581.51-.851.76c-.81.781-1.49 1.501-1.87 1.951a.34.34 0 0 0 .107.553a.33.33 0 0 0 .362-.072c.44-.39 1.26-1 2.151-1.66c.46-.361 1-.751 1.39-1.171s.781-.76 1.121-1.13c.61-1.041.23-1.121-.78-.521\"/><path fill=\"currentColor\" d=\"M18.858 3.167a3.22 3.22 0 0 0-.54-1.91a3.1 3.1 0 0 0-1.22-.36A74 74 0 0 0 7.793.285c-1.625-.02-3.25.07-4.862.27a5.9 5.9 0 0 0-2.181.63a.88.88 0 0 0-.33.48Q.176 2.755.14 3.868a79 79 0 0 0 0 9.394a.29.29 0 0 0 .517.148a.3.3 0 0 0 .063-.218c-.07-.78 0-3.291.13-5.782c.11-1.76.25-3.512.42-4.592a1 1 0 0 1 0-.18C2.63 3.688 8.163 8.08 9.863 8.09a2.4 2.4 0 0 0 1-.3a35.3 35.3 0 0 0 7.054-5.522a8.4 8.4 0 0 1 .19 1.54c.06 1 .05 2.171 0 3.392a.34.34 0 0 0 .67 0c.118-1.34.144-2.688.08-4.032m-5.152 1.56c-1 .691-2 1.331-2.801 1.762a3.3 3.3 0 0 1-1 .47a3 3 0 0 1-.931-.35c-.69-.34-1.57-.85-2.501-1.421A90 90 0 0 1 1.48 1.968a7 7 0 0 1 1.6-.34a42 42 0 0 1 4.723-.24a87 87 0 0 1 9.193.39q.198.034.39.09a32 32 0 0 1-3.681 2.86\"/><path fill=\"#0c6fff\" d=\"M13.746 8.07a5 5 0 0 0-.37-.451l-.08-.08c-1.34-.73-1.38-.27-.88.7l.14.16q.198.207.42.39c.44.38.84.68 1 .86a.33.33 0 0 0 .566-.24a.35.35 0 0 0-.096-.24c-.07-.2-.34-.63-.7-1.1\"/></g></svg>",
  "send": "<svg class=\"sms-icon sms-icon-send\" viewBox=\"0 0 24 24\" width=\"24\" height=\"24\" aria-hidden=\"true\" focusable=\"false\" xmlns=\"http://www.w3.org/2000/svg\"><g fill=\"none\"><path fill=\"currentColor\" d=\"M23.997 2.486a1.94 1.94 0 0 0-.5-1.311a2.56 2.56 0 0 0-2.003-.24q-1.833.405-3.613 1c-.61.18-1.211.391-1.802.621c-.88.33-1.742.711-2.612 1.091A49 49 0 0 0 8.782 6a26.6 26.6 0 0 0-4.284 3.003l-3.433 3.073l-.791.79a1.7 1.7 0 0 0-.25.34a.4.4 0 0 0 0 .271a.68.68 0 0 0 .4.5c.387.132.792.2 1.201.2c.44 0 1.221 0 1.892.1c.34-.01.678.038 1 .14l.191 2.233c.06.64.09 1.141.09 1.612c0 .75-.1 2.052-.1 3.073a.34.34 0 1 0 .68 0c0-1.001.13-2.323.14-3.073c0-.49 0-1.001-.07-1.672c-.07-.67-.07-1.511-.15-2.002s-.09-.76-1.34-1c-.741-.091-1.762-.141-2.313-.171l-.55-.08l.58-.57l3.453-3.004a24.8 24.8 0 0 1 4.144-2.912a50 50 0 0 1 4.595-2.183c.85-.36 1.712-.71 2.572-1a32 32 0 0 1 5.646-1.522c.9.39.77.73.75 1a7.2 7.2 0 0 1-.27 1.492l-1.29 4.365c-.261.87-.541 1.681-.832 2.472c-.71 1.912-1.491 3.704-2.212 5.776q-.254.706-.6 1.371c-.37.7-.791 1.371-1.182 2.002q-.165.306-.38.58l-.1.12l-.06-.09l-1.001-1.571a25 25 0 0 0-1.582-1.952a21 21 0 0 0-1.791-1.782c-.43-.36-1.642-1.36-2.002-.64c-.1.13-.21.38-.27.45L8.09 17.441l-1.18 2.092c-.421.73-.922 1.421-1.372 2.152c-.19.32-.38.65-.54 1.001a.3.3 0 0 0 .14.4s.28.23.69-.08s.53-.39.76-.57c.231-.18.762-.55 1.132-.811c.37-.26.67-.45 1.001-.68l1.521-1.062c.801-.57 1.572-1.16 2.323-1.791l.17.19a27 27 0 0 1 1.491 1.912l.901 1.541q.139.256.31.49a.55.55 0 0 0 .45.17c.238-.038.46-.142.642-.3c.284-.275.53-.589.73-.93c.41-.631.861-1.322 1.251-2.002q.405-.719.691-1.492c.74-2.062 1.562-3.834 2.282-5.725c.32-.821.611-1.652.881-2.543l1.301-4.404a8 8 0 0 0 .33-2.513M9.102 19.283q-.519.334-1 .72c-.341.27-.661.55-1.002.851l-.75.77c.39-.59.8-1.16 1.16-1.76l1.242-2.003l1.151-1.651c.05-.06.2-.31.26-.41s.2.13.31.21s.451.41.581.52c.34.31.68.66 1.001 1c-.95.632-1.982 1.142-2.953 1.753\"/><path fill=\"#0c6fff\" d=\"M13.687 9.673c-.53.58-1.001 1.191-1.522 1.822a29 29 0 0 0-1.631 2.202c-.11.16-.21.33-.31.49c-.26.792.11.671.8.08l.09-.14c.56-.71 1.191-1.38 1.782-2.001c.95-1.091 2.002-2.092 3.003-3.083L18.12 6.95a135 135 0 0 0 3.253-3.113C22.996.995 18.582 4.998 16.2 7.17c-.87.83-1.711 1.621-2.512 2.502m-.401-3.062a68 68 0 0 0-4.074 3.003l-3.164 2.573c-.2.18-.43.37-.66.56c-.48.6-.41.821.68.34c.16-.11.32-.22.45-.33l3.304-2.362l8.228-5.675c.81-.551 1.592-1.102 2.403-1.632c.19-.67-1.232-.2-2.403.49l-.53.32c-1.422.892-2.853 1.762-4.234 2.713\"/></g></svg>",
  "incoming": "<svg class=\"sms-icon sms-icon-incoming\" viewBox=\"0 0 24 24\" width=\"24\" height=\"24\" aria-hidden=\"true\" focusable=\"false\" xmlns=\"http://www.w3.org/2000/svg\"><g fill=\"none\" fill-rule=\"evenodd\" clip-rule=\"evenodd\"><path fill=\"currentColor\" d=\"M22.76 9.343c-.482-.4-3.007-2.334-4.89-3.667a.305.305 0 1 0-.361.491c.841.641 1.663 1.293 2.384 1.874c2.706 2.164 2.475 1.863 2.626 2.915a34.4 34.4 0 0 0-5.01 2.004c-1.794.882-3.006 1.673-4.268 2.365a5.8 5.8 0 0 0-2.115-.872a4.5 4.5 0 0 0-1.833.762c-.561-.441-1.303-1.002-2.114-1.644a35 35 0 0 0-5.2-3.056c.1-.731.22-.61.14-.67c.862-.832 2.595-2.335 4.389-3.708a.34.34 0 1 0-.401-.551C4.674 6.588 2.54 8.1 1.327 9.143C.285 10.014.265 20.114.617 22.499a.3.3 0 0 0 .33.26l.691-.37a48.8 48.8 0 0 1 8.086-6.112c1.372-.802 1.272-.832 2.525-.15a107 107 0 0 1 9.378 6.462c0 .29.29.24-2.114.29s-16.462.09-17.825 0a.35.35 0 0 0 0 .692c1.683.1 19.688.731 20.58.25a.7.7 0 0 0 .29-.3c.612-1.173 1.864-12.795.201-14.178M1.196 21.848c0-2.475.672-10.46.682-10.541a53 53 0 0 0 6.693 4.369a46.7 46.7 0 0 0-7.375 6.171m20.56.05a86 86 0 0 0-7.845-6.112c5.24-2.004 7.244-3.617 8.677-4.158a54 54 0 0 1-.832 10.27\"/><path fill=\"#0c6fff\" d=\"M6.578 8.341c.35 1.473 3.947 4.85 5.66 5.01s4.77-4.529 4.62-5.48c-.15-.953-1.333-.862-2.225-1.073h-.37A57 57 0 0 0 12.71.225a.34.34 0 1 0-.642.23c.702 2.075 1.263 6.484 1.393 6.774c.21.461.732.43 1.002.491c.39.1 1.062.14 1.363.24c-.06.08-.07.301-.16.471C15.003 9.744 13 12.26 12.338 12.2c-1.232-.11-4.349-3.136-4.63-3.938q.132-.084.281-.13c2.255-.571 2.285-.06 2.616-2.004c0-.08.831-5.741.811-5.821c-.11-.401-.49-.301-.621-.06c-.13.24-.21 1.082-.651 3.757c-.501 3.106-.602 2.635-.662 2.895c-1.362.271-3.216.16-2.905 1.443\"/></g></svg>",
  "mailbox": "<svg class=\"sms-icon sms-icon-mailbox\" viewBox=\"0 0 24 24\" width=\"24\" height=\"24\" aria-hidden=\"true\" focusable=\"false\" xmlns=\"http://www.w3.org/2000/svg\"><g fill=\"none\"><path fill=\"currentColor\" d=\"m20.37.632l-5.297-.59c-2.65-.17-5.148.22-7.727.3c-3.997.12-3.118 1.42-3.098 3.518c0 4.208-.32 6.337.41 6.267c.45-.05.21-.39.23-2.109c0-1.379.14-2.758.17-4.148c0-2.158-.77-2.558 2.298-2.558c2.54 0 5.168-.3 7.627-.09c7.666.77 6.246.58 6.566.64c.154.573.188 1.172.1 1.759c-.15 6.636-.22.28 0 14.262c0 .1.06 5.138 0 4.818a1.15 1.15 0 0 1-.57.3c-1.789.52-2.748-.09-2.868.51s.43.48.88.48c3.808 0 3.358-1.22 3.408-2.27c.22-18.53.14-12.133.16-13.523l.21-4.517c.13-3.289-.6-2.879-2.5-3.049\"/><path fill=\"#0c6fff\" d=\"M15.083 5.59c3.838-.29 4.187-.45 4.137-.86s-.07-.3-4.287-.29h-2.609c-4.438.21-4.668.3-4.668.65a.32.32 0 0 0 .35.36c2.352.236 4.718.282 7.077.14M7.217 8.678c0 1.11 11.114.16 11.244.19a.37.37 0 0 0 .17-.71c-2.19-.66-10.995.21-11.085.21a.32.32 0 0 0-.33.31\"/><path fill=\"currentColor\" d=\"M15.742 11.806c-.67-.58-6.366-.36-7.246-.32c-3.058.15-6.127.58-6.996 1.23a.75.75 0 0 0-.26.43a11 11 0 0 0-.12 1.889c-.02 2.603.1 5.205.36 7.796a.33.33 0 0 0 .37.27c.47-.08.1-.18.1-5.158c0-1.469 0-2.918.12-3.828c1.059.8 2.868 2.14 4.397 3.059c2.569 1.539 2.929 1.359 4.938-.29a33 33 0 0 0 3.658-3.558c.163 1.01.244 2.034.24 3.058a40 40 0 0 1-.25 5.647c-.8 0-.68.13-7.477.59c-5.447.38-5.627.16-5.617.67s-.36.6 10.995-.07c3.048-.19 3.048-.06 3.238-1.27c.223-1.874.33-3.76.32-5.647c0-1.06-.01-3.828-.77-4.498m-3.798 3.229a22 22 0 0 1-2.888 1.999c-.64 0-6.207-3.279-6.757-3.608c1.83-.85 10.055-.82 12.184-.63a30 30 0 0 1-2.539 2.239\"/></g></svg>"
});

const deliveryVisual = (message) => {
  if (message.direction !== "out") return null;
  if (message.router_key && message.status === "sent_router") {
    return { kind: "success", title: "Подтверждено: SMS есть в отправленных ZTE (не отчёт о доставке)" };
  }
  if (["failed_router", "unknown", "unconfirmed_router", "draft_router"].includes(message.status)) {
    return { kind: "warning", title: "Отправка не подтверждена роутером ZTE" };
  }
  return { kind: "pending", title: "Ожидаем появления SMS в отправленных ZTE" };
};


class ZteSmsMessengerPanel extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._hass = null;
    this._data = null;
    this._selected = null;
    this._entryId = null;
    this._temporaryNumber = null;
    this._search = "";
    this._drafts = {};
    this._loading = false;
    this._sending = false;
    this._unsub = null;
    this._subscribedConnection = null;
    this._mounted = false;
    this._notice = "";
    this._refreshScheduled = false;
    this._refreshPending = false;
  }
  set hass(value) {
    this._hass = value;
    if (this.isConnected && this._mounted) this._subscribe();
  }
  set panel(value) { this._panel = value; }
  set narrow(value) { this._narrow = value; }
  connectedCallback() {
    if (!this._mounted) this._mount();
    this._subscribe();
    this._refresh();
  }
  disconnectedCallback() {
    if (this._unsub) this._unsub();
    this._unsub = null;
    this._subscribedConnection = null;
  }
  _subscribe() {
    const connection = this._hass?.connection;
    if (!connection || this._subscribedConnection === connection) return;
    if (this._unsub) this._unsub();
    this._subscribedConnection = connection;
    connection.subscribeEvents((event) => {
      if (!this._entryId || event.data?.entry_id === this._entryId) this._queueRefresh();
    }, "zte_sms_messenger_updated").then((unsub) => {
      if (this._subscribedConnection === connection) this._unsub = unsub;
      else unsub();
    }).catch(() => { this._subscribedConnection = null; });
  }
  _queueRefresh() {
    if (this._refreshScheduled) return;
    this._refreshScheduled = true;
    setTimeout(() => { this._refreshScheduled = false; if (this.isConnected) this._refresh(); }, 120);
  }
  async _refresh() {
    if (!this._hass || !this.isConnected) return;
    if (this._loading) { this._refreshPending = true; return; }
    this._loading = true;
    const requested = this._entryId;
    try {
      const args = { type: "zte_sms_messenger/state" };
      if (this._entryId) args.entry_id = this._entryId;
      const data = await this._hass.callWS(args);
      if (requested !== this._entryId) return;
      this._data = data;
      this._entryId = data.selected?.entry_id || null;
      if (this._selected === null && !this._narrow && data.selected?.messages?.length) {
        const newest = [...data.selected.messages].sort((a, b) => Date.parse(b.date || 0) - Date.parse(a.date || 0))[0];
        this._selected = newest.number;
      }
      this._render();
    } catch (error) {
      this._notice = `Ошибка загрузки: ${error?.message || "нет связи с Home Assistant"}`;
      this._render();
    } finally {
      this._loading = false;
      if (this._refreshPending || requested !== this._entryId) {
        this._refreshPending = false;
        this._queueRefresh();
      }
    }
  }
  _mount() {
    this._mounted = true;
    this.shadowRoot.innerHTML = `
      <style>
        :host { --sms-card: var(--card-background-color,#fff); --sms-fg:var(--primary-text-color,#202532); --sms-sub:var(--secondary-text-color,#687382); --sms-border:var(--divider-color,#e4e6ed); --sms-bg:var(--primary-background-color,#f5f6f9); --sms-accent:var(--primary-color,#168bd4); --sms-bubble:var(--secondary-background-color,#f0f3f7); display:block; height:100%; min-height:calc(100vh - 60px); color:var(--sms-fg); font:400 14px/1.45 Roboto,"Arial",sans-serif; }
        *{box-sizing:border-box} button,select,input,textarea{font:inherit;color:inherit} button{cursor:pointer} button:disabled{opacity:.5;cursor:not-allowed}
        .panel{height:calc(100vh - 2px); min-height:550px; display:flex; flex-direction:column;background:var(--sms-bg)}
        .topbar{height:65px;flex-shrink:0;display:flex;align-items:center;gap:12px;padding:0 21px;background:var(--sms-card);border-bottom:1px solid var(--sms-border)}
        .topbar strong{font-size:18px;font-weight:650;letter-spacing:-.3px}.logo{width:37px;height:37px;display:grid;place-items:center;border-radius:12px;background:color-mix(in srgb,var(--sms-accent) 15%,transparent);color:var(--sms-fg)}.logo .sms-icon{width:24px;height:24px}
        .unread-total{display:inline-flex;align-items:center;justify-content:center;min-width:21px;padding:2px 6px;border-radius:12px;background:var(--sms-accent);color:#fff;font-size:11px;font-weight:700}.unread-total[hidden]{display:none}.spacer{flex:1}.router{font-size:13px;border:1px solid var(--sms-border);border-radius:9px;padding:8px 10px;max-width:215px;background:var(--sms-bg)}
        .icon-btn{display:grid;place-items:center;background:transparent;border:none;border-radius:9px;width:36px;height:36px;color:var(--sms-sub)}.icon-btn:hover{background:var(--sms-bg);color:var(--sms-fg)}
        .body{display:grid;grid-template-columns:minmax(275px,340px) minmax(0,1fr);flex:1;min-height:0;max-width:1600px;width:100%;margin:auto;border-left:1px solid var(--sms-border);border-right:1px solid var(--sms-border)}
        .left{min-height:0;display:flex;flex-direction:column;background:var(--sms-card);border-right:1px solid var(--sms-border)}
        .left-head{padding:19px 16px 13px}.left-title{display:flex;align-items:center;justify-content:space-between;margin-bottom:15px}.left-title b{font-size:19px}.muted{color:var(--sms-sub)}.small{font-size:12px}
        .circle-plus{border:0;background:var(--sms-accent);color:#fff;border-radius:10px;height:35px;width:35px;font-size:23px;display:grid;place-items:center;line-height:1}
        .search{width:100%;padding:11px 13px 11px 36px;border:1px solid var(--sms-border);border-radius:10px;outline:none;background:var(--sms-bg);font-size:13px}
        .search-box{position:relative}.search-box::before{content:'⌕';position:absolute;left:13px;top:3px;color:var(--sms-sub);font-size:25px}
        .threads{overflow:auto;min-height:0;flex:1;padding:2px 8px 12px}.thread{width:100%;display:flex;align-items:center;gap:12px;text-align:left;border:0;background:transparent;padding:12px 10px;border-radius:11px;margin:2px 0}.thread:hover{background:var(--sms-bg)}.thread.active{background:color-mix(in srgb,var(--sms-accent) 10%,var(--sms-card))}
        .avatar{height:43px;width:43px;display:grid;flex-shrink:0;place-items:center;border-radius:50%;background:color-mix(in srgb,var(--sms-accent) 18%,var(--sms-card));color:var(--sms-accent);font-size:18px;font-weight:650}
        .thread-info{min-width:0;flex:1}.line{display:flex;align-items:center;gap:8px}.thread-name{font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;flex:1}.preview{font-size:12px;color:var(--sms-sub);overflow:hidden;text-overflow:ellipsis;white-space:nowrap;margin-top:3px}.date{color:var(--sms-sub);font-size:11px;flex-shrink:0}.unread{display:inline-flex;align-items:center;gap:4px;background:color-mix(in srgb,var(--sms-accent) 17%,var(--sms-card));color:var(--sms-fg);min-width:25px;padding:2px 5px;border-radius:10px;text-align:center;font-size:11px;font-weight:700}.unread .sms-icon{width:15px;height:15px;flex-shrink:0}
        .chat{display:flex;flex-direction:column;min-width:0;min-height:0;background:var(--sms-bg)}.chat-head{display:flex;align-items:center;gap:12px;border-bottom:1px solid var(--sms-border);background:var(--sms-card);padding:11px 20px;min-height:70px}.chat-name{font-weight:650;font-size:16px;max-width:100%;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.chat-number{font-size:12px;color:var(--sms-sub)}.mobile-back{display:none}
        .messages{flex:1;overflow:auto;min-height:0;display:block;padding:22px clamp(15px,4vw,55px)}.message-row{display:flex;justify-content:flex-start;align-items:flex-start;margin-bottom:10px}.message-row.out{justify-content:flex-end}.message{width:max-content;max-width:min(78%,540px);height:auto;min-height:0;flex:none;border:1px solid var(--sms-border);background:var(--sms-card);padding:10px 14px;border-radius:13px 13px 13px 4px;box-shadow:0 1px 2px #00000008;overflow-wrap:anywhere;white-space:normal}
        .message.out{background:color-mix(in srgb,var(--sms-accent) 14%,var(--sms-card));border-color:color-mix(in srgb,var(--sms-accent) 14%,var(--sms-border));border-radius:13px 13px 4px 13px}
        .msg-text{font-size:14px;line-height:1.55;white-space:pre-wrap;overflow-wrap:anywhere}.msg-meta{font-size:10px;color:var(--sms-sub);margin-top:7px;display:flex;align-items:center;justify-content:flex-end;gap:5px;min-height:26px}.msg-actions{position:static;flex:0 0 26px;opacity:0;transition:opacity .12s}.message:hover .msg-actions,.message:focus-within .msg-actions{opacity:1}.msg-delete{display:grid;place-items:center;width:26px;height:26px;padding:0;border:0;border-radius:6px;background:transparent;color:var(--sms-sub);cursor:pointer}.msg-delete:hover{background:transparent}.msg-delete:focus-visible{outline:2px solid var(--sms-accent);outline-offset:1px}.sms-icon{display:block;width:20px;height:20px;flex-shrink:0}.sms-delivery{display:inline-flex;align-items:center;justify-content:center;width:22px;height:24px;flex:0 0 22px}.sms-delivery .sms-icon{width:19px;height:19px}.sms-delivery.pending{color:var(--sms-sub)}.sms-delivery.success{color:var(--success-color,#21976a)}.sms-delivery.warning{color:var(--error-color,#c45252)}@media(hover:none){.msg-actions{opacity:1}}
        .compose{padding:13px clamp(14px,3vw,34px);border-top:1px solid var(--sms-border);background:var(--sms-card)}.compose-row{display:flex;align-items:flex-end;gap:12px}.compose textarea{width:100%;flex:1;resize:none;min-height:46px;max-height:140px;padding:12px 15px;border:1px solid var(--sms-border);border-radius:12px;background:var(--sms-bg);outline:none;line-height:1.45}.compose textarea:focus,.search:focus{border-color:var(--sms-accent)}
        .send{display:grid;place-items:center;flex-shrink:0;min-width:47px;height:46px;padding:0 12px;border:0;border-radius:12px;background:var(--sms-accent);color:#fff}.send .sms-icon{width:25px;height:25px}.counter{font-size:11px;color:var(--sms-sub);margin:7px 4px 0}.counter.bad{color:var(--error-color,#c43b3b)}
        .empty{color:var(--sms-sub);text-align:center;align-self:center;margin:auto;padding:35px;max-width:380px}.empty .icon{font-size:44px;margin-bottom:12px;color:var(--sms-accent)}.empty b{display:block;color:var(--sms-fg);font-size:16px;margin-bottom:7px}
        .notice{font-size:12px;background:var(--sms-bg);color:var(--sms-sub);padding:7px 14px;border-bottom:1px solid var(--sms-border)}.status{font-size:11px;padding:5px 9px;border-radius:15px;background:var(--sms-bg);color:var(--sms-sub)}.status.ok{color:var(--success-color,#21976a)}.status.warning{color:var(--error-color,#c45252)}
        .modal{position:fixed;inset:0;z-index:2000;display:grid;place-items:center;background:#0007;padding:15px}.modal[hidden]{display:none}.dialog{width:min(440px,100%);background:var(--sms-card);border-radius:17px;padding:25px;box-shadow:0 10px 48px #0005}.dialog h3{margin:0 0 15px;font-size:20px}.dialog label{font-size:12px;color:var(--sms-sub)}.dialog input{width:100%;border:1px solid var(--sms-border);border-radius:10px;padding:12px;margin:6px 0 15px;background:var(--sms-bg)}.dialog-actions{display:flex;justify-content:flex-end;gap:8px}.secondary{border:1px solid var(--sms-border);border-radius:9px;padding:10px 15px;background:transparent}.primary{border:0;border-radius:9px;padding:10px 15px;background:var(--sms-accent);color:#fff}
        @media(max-width:760px){.topbar{padding:0 12px;gap:8px}.topbar strong{font-size:15px}.logo{width:31px;height:31px}.router{max-width:135px;font-size:11px}.body{display:block}.left{height:calc(100vh - 65px)}.chat{display:none;height:calc(100vh - 65px)}.body.show-chat .left{display:none}.body.show-chat .chat{display:flex}.mobile-back{display:grid}.messages{padding:16px}.message{max-width:88%}.chat-head{padding:10px 13px}.chat-head .avatar{height:37px;width:37px}}
      </style>
      <div class="panel">
        <header class="topbar">
          <button class="icon-btn" data-action="ha-menu" title="Меню Home Assistant" aria-label="Меню Home Assistant">☰</button>
          <div class="logo">${SMS_ICONS.mailbox}</div><strong>SMS Messenger</strong><span class="unread-total" id="unread-total" hidden aria-label="Непрочитанные SMS"></span><span id="status" class="status">Подключение…</span>
          <div class="spacer"></div><select class="router" id="router" aria-label="Выбрать ZTE роутер"></select>
          <button class="icon-btn" data-action="refresh" title="Обновить">⟳</button>
        </header>
        <div class="notice" id="notice" hidden></div>
        <div class="body" id="body">
          <aside class="left">
            <div class="left-head"><div class="left-title"><b>Сообщения</b><button class="circle-plus" data-action="new" title="Новый чат">+</button></div>
              <div class="search-box"><input class="search" id="search" placeholder="Поиск по перепискам" aria-label="Поиск"></div>
            </div>
            <div class="threads" id="threads"></div>
          </aside>
          <main class="chat">
            <div class="chat-head" id="chat-head"></div>
            <div class="messages" id="messages"></div>
            <div class="compose" id="compose" hidden>
              <div class="compose-row"><textarea id="draft" rows="2" placeholder="Введите SMS…" aria-label="Текст SMS"></textarea>
                <button class="send" id="send" data-action="send" title="Отправить SMS" aria-label="Отправить SMS">${SMS_ICONS.send}</button>
              </div><div class="counter" id="counter"></div>
            </div>
          </main>
        </div>
      </div>
      <div class="modal" id="modal" hidden>
        <div class="dialog" role="dialog" aria-modal="true" aria-label="Новая переписка">
          <h3>Новая переписка</h3><label for="new-phone">Номер телефона</label><input id="new-phone" placeholder="+48…" autocomplete="tel" />
          <div class="dialog-actions"><button class="secondary" data-action="cancel-new">Отмена</button><button class="primary" data-action="start-new">Начать чат</button></div>
        </div>
      </div>`;
    this.shadowRoot.addEventListener("click", (event) => this._click(event));
    this.shadowRoot.querySelector("#router").addEventListener("change", (event) => {
      this._entryId = event.target.value;
      this._selected = null;
      this._temporaryNumber = null;
      this._refresh();
    });
    this.shadowRoot.querySelector("#search").addEventListener("input", (event) => {
      this._search = event.target.value.toLocaleLowerCase();
      this._renderThreads();
    });
    this.shadowRoot.querySelector("#draft").addEventListener("input", (event) => {
      if (this._selected) this._drafts[this._draftKey()] = event.target.value;
      this._renderCounter();
    });
    this.shadowRoot.querySelector("#draft").addEventListener("keydown", (event) => {
      if (event.key === "Enter" && !event.shiftKey && !event.isComposing) {
        event.preventDefault(); this._send();
      }
    });
    this.shadowRoot.querySelector("#new-phone").addEventListener("keydown", (event) => {
      if (event.key === "Enter") this._newChat();
    });
  }
  async _click(event) {
    const element = event.target.closest("[data-action]");
    if (!element) return;
    const action = element.dataset.action;
    if (action === "ha-menu") this.dispatchEvent(new Event("hass-toggle-menu", { bubbles: true, composed: true }));
    if (action === "refresh") this._refresh();
    if (action === "new") { this.shadowRoot.querySelector("#modal").hidden = false; this.shadowRoot.querySelector("#new-phone").focus(); }
    if (action === "cancel-new") this.shadowRoot.querySelector("#modal").hidden = true;
    if (action === "start-new") this._newChat();
    if (action === "open") this._openThread(element.dataset.number);
    if (action === "back") this.shadowRoot.querySelector("#body").classList.remove("show-chat");
    if (action === "alias") this._editContact();
    if (action === "send") this._send();
    if (action === "delete-message") this._deleteMessage(element.dataset.recordId);
  }
  async _deleteMessage(recordId) {
    if (!this._entryId || !recordId) return;
    if (!window.confirm("Удалить это SMS из мессенджера? На роутере ZTE оно останется.")) return;
    try {
      await this._hass.callWS({type:"zte_sms_messenger/delete", entry_id:this._entryId, record_id:recordId});
      await this._refresh();
    } catch (error) {
      this._notice = error?.message || "Не удалось удалить сообщение";
      this._renderNotice();
    }
  }
  _newChat() {
    const input = this.shadowRoot.querySelector("#new-phone");
    let number = input.value.trim().replace(/[\s().-]/g, "");
    if (number.startsWith("00")) number = "+" + number.slice(2);
    if (!canReply(number)) { input.setCustomValidity("Введите номер телефона с кодом страны"); input.reportValidity(); return; }
    input.setCustomValidity("");
    this.shadowRoot.querySelector("#modal").hidden = true;
    input.value = "";
    this._temporaryNumber = number;
    this._openThread(number);
  }
  _draftKey() { return `${this._entryId || ""}:${this._selected || ""}`; }
  async _openThread(number) {
    this._selected = number;
    this.shadowRoot.querySelector("#body").classList.add("show-chat");
    this._renderThreads();
    this._renderChat(true);
    if (this._entryId) {
      try {
        await this._hass.callWS({ type: "zte_sms_messenger/read", entry_id: this._entryId, number });
        this._queueRefresh();
      } catch (_) { /* Read marking is local-only; display still functions. */ }
    }
  }
  async _editContact() {
    const record = this._data?.selected;
    if (!record || !this._selected) return;
    const old = record.contacts?.[this._selected] || "";
    const name = window.prompt("Имя контакта (пусто — удалить)", old);
    if (name === null) return;
    try {
      await this._hass.callWS({ type: "zte_sms_messenger/contact", entry_id: this._entryId, number: this._selected, name });
      this._refresh();
    } catch (error) { this._notice = error?.message || "Не удалось сохранить контакт"; this._renderNotice(); }
  }
  async _send() {
    if (this._sending) return;
    const message = this.shadowRoot.querySelector("#draft").value.trim().replace(/\r?\n/g, " ");
    const number = this._selected;
    if (!canReply(number) || !message.trim()) return;
    if (`${number},${message}`.length > 255) {
      this._notice = "Лимит ZTE NG Router: номер и текст вместе не более 255 символов.";
      this._renderNotice(); return;
    }
    this._sending = true; this._renderCounter();
    try {
      await this._hass.callWS({ type: "zte_sms_messenger/send", entry_id: this._entryId, number, message });
      delete this._drafts[this._draftKey()];
      this.shadowRoot.querySelector("#draft").value = "";
      this._notice = "SMS принято модемом. Это не подтверждение доставки адресату. Переносы строк заменяются пробелами.";
      await this._refresh();
    } catch (error) {
      this._notice = error?.message || "Результат отправки неизвестен. Проверьте роутер.";
      await this._refresh();
    } finally { this._sending = false; this._renderCounter(); this._renderNotice(); }
  }
  _threads() {
    const data = this._data?.selected;
    if (!data) return [];
    const groups = new Map();
    for (const msg of data.messages || []) {
      const number = msg.number || "Неизвестный";
      if (!groups.has(number)) groups.set(number, { number, messages: [], unread: 0 });
      const group = groups.get(number);
      group.messages.push(msg);
      if (msg.direction === "in" && !msg.read) group.unread++;
    }
    if (this._temporaryNumber && !groups.has(this._temporaryNumber)) groups.set(this._temporaryNumber,
      { number: this._temporaryNumber, messages: [], unread: 0 });
    return [...groups.values()].map((group) => {
      group.messages.sort((a, b) => Date.parse(a.date || 0) - Date.parse(b.date || 0));
      group.last = group.messages[group.messages.length - 1];
      group.name = data.contacts?.[group.number] || group.number;
      return group;
    }).sort((a, b) => Date.parse(b.last?.date || 0) - Date.parse(a.last?.date || 0));
  }
  _render() {
    const data = this._data;
    const router = this.shadowRoot.querySelector("#router");
    if (!router) return;
    router.innerHTML = (data?.routers || []).map((r) =>
      `<option value="${htmlEscape(r.entry_id)}">${htmlEscape(r.title)}</option>`).join("");
    if (this._entryId) router.value = this._entryId;
    const cap = data?.selected?.capabilities;
    const status = this.shadowRoot.querySelector("#status");
    status.textContent = !cap ? "Нет роутера" : cap.reauth_required ? "Нужен вход" : cap.paused ? "Пауза" : !cap.online ? "Нет связи" : !cap.inbox_available ? "SMS недоступны" : "На связи";
    status.className = `status ${cap?.online && cap?.inbox_available && !cap?.paused ? "ok" : "warning"}`;
    const unreadTotal = (data?.selected?.messages || []).filter(
      (message) => message.direction === "in" && !message.read
    ).length;
    const badge = this.shadowRoot.querySelector("#unread-total");
    if (badge) {
      badge.hidden = unreadTotal === 0;
      badge.textContent = unreadTotal > 99 ? "99+" : String(unreadTotal);
      badge.title = `${unreadTotal} непрочитанных SMS`;
    }
    this._renderNotice();
    this._renderThreads();
    this._renderChat(false);
  }
  _renderNotice() {
    const notice = this.shadowRoot.querySelector("#notice");
    if (!notice) return;
    notice.hidden = !this._notice;
    notice.textContent = this._notice;
  }
  _renderThreads() {
    const list = this.shadowRoot.querySelector("#threads");
    if (!list) return;
    const threads = this._threads().filter((group) => {
      if (!this._search) return true;
      return group.number.toLocaleLowerCase().includes(this._search)
        || group.name.toLocaleLowerCase().includes(this._search)
        || group.messages.some((m) => (m.text || "").toLocaleLowerCase().includes(this._search));
    });
    if (!threads.length) {
      list.innerHTML = `<div class="empty">${this._search ? "Совпадений нет" : "Пока нет сообщений. Нажмите + для нового чата."}</div>`;
      return;
    }
    list.innerHTML = threads.map((group) => {
      const msg = group.last;
      const summary = msg?.text ? `${msg.direction === "out" ? "Вы: " : ""}${msg.text}` : "Новая переписка";
      const avatar = (group.name[0] || "?").toUpperCase();
      return `<button class="thread ${this._selected === group.number ? "active" : ""}" data-action="open" data-number="${htmlEscape(group.number)}">
        <div class="avatar">${htmlEscape(avatar)}</div><div class="thread-info">
          <div class="line"><span class="thread-name">${htmlEscape(group.name)}</span><span class="date">${formatTime(msg?.date, true)}</span></div>
          <div class="line"><span class="preview">${htmlEscape(summary)}</span>${group.unread ? `<span class="unread" title="${group.unread} непрочитанных SMS">${SMS_ICONS.incoming}<span>${group.unread}</span></span>` : ""}</div>
        </div></button>`;
    }).join("");
  }
  _renderChat(scrollBottom) {
    const header = this.shadowRoot.querySelector("#chat-head");
    const box = this.shadowRoot.querySelector("#messages");
    const compose = this.shadowRoot.querySelector("#compose");
    if (!header || !box || !compose) return;
    const group = this._threads().find((item) => item.number === this._selected);
    if (!group) {
      this._renderedThreadKey = null;
      this._scrollGeneration = (this._scrollGeneration || 0) + 1;
      header.innerHTML = `<span class="muted">Выберите переписку</span>`;
      box.innerHTML = `<div class="empty"><div class="icon">✉</div><b>Ваши SMS в Home Assistant</b>Выберите контакт слева или создайте новую переписку.</div>`;
      compose.hidden = true;
      return;
    }
    const threadKey = `${this._entryId || ""}:${group.number}`;
    const previousScrollTop = box.scrollTop;
    const nearBottom = box.scrollHeight - previousScrollTop - box.clientHeight < 90;
    const followBottom = scrollBottom || this._renderedThreadKey !== threadKey || nearBottom;
    this._renderedThreadKey = threadKey;
    const renderGeneration = (this._scrollGeneration || 0) + 1;
    this._scrollGeneration = renderGeneration;
    header.innerHTML = `<button class="icon-btn mobile-back" data-action="back" title="Назад">←</button>
      <div class="avatar">${htmlEscape((group.name[0] || "?").toUpperCase())}</div>
      <div style="min-width:0;flex:1"><div class="chat-name">${htmlEscape(group.name)}</div><div class="chat-number">${htmlEscape(group.number)}</div></div>
      <button class="icon-btn" data-action="alias" title="Переименовать контакт" aria-label="Переименовать контакт">✎</button>`;
    if (!group.messages.length) {
      box.innerHTML = `<div class="empty"><b>Новый разговор</b>Отправьте первое SMS на этот номер.</div>`;
    } else {
      box.innerHTML = group.messages.map((msg) => {
        const out = msg.direction === "out";
        const delivery = deliveryVisual(msg);
        return `<div class="message-row ${out ? "out" : "in"}"><div class="message ${out ? "out" : "in"}">
          <div class="msg-text">${htmlEscape(msg.text || "[Текст недоступен]")}</div>
          <div class="msg-meta"><span>${formatTime(msg.date)}</span>${delivery ? `<span class="sms-delivery ${delivery.kind}" role="img" aria-label="${delivery.title}" title="${delivery.title}">${SMS_ICONS[delivery.kind]}</span>` : ""}
            <div class="msg-actions"><button class="msg-delete" data-action="delete-message" data-record-id="${htmlEscape(msg.id)}" title="Удалить SMS из мессенджера" aria-label="Удалить SMS">${SMS_ICONS.delete}</button></div>
          </div>
        </div></div>`;
      }).join("");
    }
    compose.hidden = !canReply(group.number);
    const draft = this.shadowRoot.querySelector("#draft");
    const value = this._drafts[this._draftKey()] || "";
    if (draft && draft.value !== value) draft.value = value;
    this._renderCounter();
    // Update the composer first: changing its visibility changes the scroll viewport.
    if (followBottom) {
      box.scrollTop = box.scrollHeight;
      requestAnimationFrame(() => {
        if (this.isConnected && this._renderedThreadKey === threadKey && this._scrollGeneration === renderGeneration) {
          box.scrollTop = box.scrollHeight;
        }
      });
    } else {
      // A coordinator refresh must not yank the user away from older messages.
      box.scrollTop = previousScrollTop;
    }
  }
  _renderCounter() {
    const counter = this.shadowRoot.querySelector("#counter");
    const send = this.shadowRoot.querySelector("#send");
    const draft = this.shadowRoot.querySelector("#draft");
    if (!counter || !send || !draft) return;
    const length = `${this._selected || ""},${draft.value.trim().replace(/\r?\n/g, " ")}`.length;
    const allowed = 255 - String(this._selected || "").length - 1;
    const cap = this._data?.selected?.capabilities;
    const ready = !!cap?.online && !!cap?.send_available && !cap?.paused && !cap?.reauth_required;
    counter.textContent = `Текст: ${draft.value.length} / ${allowed} символов · ${ready ? "SMS через ZTE NG Router" : "Отправка недоступна"} · Enter — отправить`;
    counter.classList.toggle("bad", length > 255);
    send.disabled = !ready || !draft.value.trim() || length > 255 || this._sending;
  }
}

if (!customElements.get("zte-sms-messenger-panel")) {
  customElements.define("zte-sms-messenger-panel", ZteSmsMessengerPanel);
}
