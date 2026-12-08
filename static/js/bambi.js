// Efectos visuais de Bambi. Sen este ficheiro a web funciona igual, só sen animacións.
(function () {
  'use strict';

  var menosMovemento = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  // Estrelas que tintinean nos elementos marcados con data-ceo-estrelado
  document.querySelectorAll('[data-ceo-estrelado]').forEach(function (ceo) {
    var capa = document.createElement('div');
    capa.className = 'estrelas';
    capa.setAttribute('aria-hidden', 'true');

    var total = window.innerWidth < 576 ? 45 : 90;
    for (var i = 0; i < total; i++) {
      var estrela = document.createElement('span');
      var brillo = Math.random() < 0.15;
      estrela.className = brillo ? 'estrela brillo' : 'estrela';
      estrela.style.left = (Math.random() * 100).toFixed(2) + '%';
      estrela.style.top = (Math.random() * 100).toFixed(2) + '%';
      estrela.style.setProperty('--tamano', (brillo ? 10 + Math.random() * 10 : 1.5 + Math.random() * 2.5).toFixed(1) + 'px');
      estrela.style.setProperty('--duracion', (2 + Math.random() * 4).toFixed(2) + 's');
      estrela.style.setProperty('--atraso', (-Math.random() * 6).toFixed(2) + 's');
      capa.appendChild(estrela);
    }

    ceo.insertBefore(capa, ceo.firstChild);

    // Paralaxe suave: as estrelas baixan máis lentas ca a páxina
    if (!menosMovemento) {
      var pendente = false;
      window.addEventListener('scroll', function () {
        if (pendente) return;
        pendente = true;
        window.requestAnimationFrame(function () {
          capa.style.transform = 'translateY(' + (window.scrollY * 0.35).toFixed(1) + 'px)';
          pendente = false;
        });
      }, { passive: true });
    }
  });

  // Sombra na cabeceira cando se baixa
  var cabeceira = document.querySelector('.cabeceira-principal');
  if (cabeceira) {
    var actualizarSombra = function () {
      cabeceira.classList.toggle('con-sombra', window.scrollY > 8);
    };
    window.addEventListener('scroll', actualizarSombra, { passive: true });
    actualizarSombra();
  }

  // Aparición dos bloques ao baixar
  if (menosMovemento || !('IntersectionObserver' in window)) return;

  var selector = [
    '#contido .titulo-seccion', '#contido .libro', '#contido .card', '#contido .list-group-item',
    '#contido .table-responsive', '#contido .portada-busca', '#contido .cabeceira-centro .container'
  ].join(', ');

  var observador = new IntersectionObserver(function (entradas) {
    entradas.forEach(function (entrada) {
      if (entrada.isIntersecting) {
        entrada.target.classList.add('visible');
        observador.unobserve(entrada.target);
      }
    });
  }, { threshold: 0.12, rootMargin: '0px 0px -40px 0px' });

  // querySelectorAll devolve os pais antes cós fillos: non se anima nada dentro dun bloque que xa se anima
  document.querySelectorAll(selector).forEach(function (el) {
    if (el.parentElement.closest('.revelar')) return;
    // Os irmáns (ou as columnas dunha grella) aparecen en cascada
    var item = el.closest('.col') || el;
    var indice = Array.prototype.indexOf.call(item.parentElement.children, item);
    el.style.setProperty('--atraso-revelar', ((indice % 6) * 0.08).toFixed(2) + 's');
    el.classList.add('revelar');
    observador.observe(el);
  });
})();
