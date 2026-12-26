/* First-party static site glue. TopTen's own original JS handles its navigation and Swiper. */
(function(){'use strict';
  document.querySelectorAll('a[href="#"]').forEach(function(a){
    if (a.textContent.trim() === '') a.setAttribute('aria-hidden','true');
  });
})();
