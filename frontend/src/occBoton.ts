// Botón de marcadores ("bookmarklet") para OCC.
// Se ejecuta dentro de la pestaña de OCC que el usuario ya tiene abierta: lee las
// vacantes que se ven en pantalla y las manda a busco_chamba en una pestaña nueva.
// busco_chamba nunca se conecta a OCC, así que no hay nada que bloquear.
//
// La función se convierte a texto con toString(): no puede usar nada de fuera de
// ella (ni imports ni variables del módulo).

interface VacanteOCC {
  url: string;
  titulo: string | null;
  empresa: string | null;
  ubicacion: string | null;
  sueldo: string | null;
  publicada: string | null;
  texto: string;
}

function leerOCC(app: string) {
  if (!/(^|\.)occ\.com\.mx$/.test(location.hostname)) {
    alert("busco_chamba: abre primero una búsqueda o una vacante en occ.com.mx y pulsa el botón ahí.");
    return;
  }
  const RE = /\/empleo\/oferta\/(\d+)/;
  const urlDe = (id: string) => "https://www.occ.com.mx/empleo/oferta/" + id + "/";
  // innerText no existe en elementos SVG: se usa textContent como respaldo.
  const texto = (el: Element | null) => String((el as HTMLElement | null)?.innerText ?? el?.textContent ?? "");
  const lineas = (el: Element | null) => texto(el).split("\n").map((s) => s.trim()).filter(Boolean);

  // Textos de los elementos "hoja" (sin hijos): separa datos que en pantalla van
  // en la misma línea (empresa · ciudad · sueldo).
  const hojas = (el: Element) => {
    const out: string[] = [];
    el.querySelectorAll("*").forEach((e) => {
      if (e.children.length === 0 && !/^(SCRIPT|STYLE|SVG|PATH)$/i.test(e.tagName)) {
        const t = texto(e).trim();
        if (t) out.push(t);
      }
    });
    return out;
  };

  const idsDentro =(el: Element) => {
    const ids = new Set<string>();
    const mirar = (e: Element) => {
      // getAttribute: en enlaces SVG .href no es texto y rompería .match
      const m = String(e.getAttribute("href") || "").match(RE) || String(e.id || "").match(/^jobcard-(\d+)/);
      if (m) ids.add(m[1]);
    };
    mirar(el);
    el.querySelectorAll('a[href*="/empleo/oferta/"], [id^="jobcard-"]').forEach(mirar);
    return ids;
  };

  // Acomoda los datos de una tarjeta de OCC. En OCC el orden es:
  // empresa · (Vista / Recomendada) · título · sueldo · ciudad · fecha · prestaciones.
  const ETIQUETA = /^(empresa|vista|recomendada|nueva?|urgente|destacada|postulado|postulada|guardada|guardar|ver|ver más|compartir|postúlate|postularme|empleo|vacante)$/i;
  const SUELDO = /\$\s?\d|sueldo no mostrado/i;
  const FECHA = /^(hace |hoy$|ayer$|publicad|actualizad|\d{1,2} de [a-z]+)/i;
  const LUGAR = /(ciudad de méxico|cdmx|estado de méxico|edo\.? ?(de )?méx|jalisco|nuevo león|puebla|querétaro|guanajuato|yucatán|quintana roo|veracruz|chihuahua|sonora|baja california|coahuila|tamaulipas|sinaloa|michoacán|morelos|hidalgo|san luis potosí|aguascalientes|chiapas|oaxaca|guerrero|tabasco|campeche|durango|zacatecas|nayarit|colima|tlaxcala|remoto|home office|desde casa)/i;
  const datos = (ls: string[], titulo: string, empresaAntes: boolean) => {
    const i = ls.indexOf(titulo);
    const antes = i > 0 ? ls.slice(0, i) : [];
    const despues = i >= 0 ? ls.slice(i + 1) : ls;
    const util = (l: string) => l.length <= 90 && !ETIQUETA.test(l) && l !== titulo;
    const sueldo = despues.find((l) => SUELDO.test(l)) || antes.find((l) => SUELDO.test(l)) || null;
    const publicada = despues.find((l) => FECHA.test(l)) || null;
    const ubicacion = despues.find((l) => util(l) && l.length < 70 && LUGAR.test(l) && !SUELDO.test(l)) || null;
    const normal = (l: string) => util(l) && !SUELDO.test(l) && !FECHA.test(l) && l !== ubicacion;
    const empresa = (empresaAntes ? antes.filter(normal)[0] : undefined) || despues.filter(normal)[0] || null;
    return { sueldo, publicada, empresa, ubicacion };
  };

  const vacantes = new Map<string, VacanteOCC>();
  const enDetalle = location.pathname.match(RE);

  if (enDetalle) {
    // Página de una sola vacante: se toma el texto completo del anuncio.
    const h1 = document.querySelector("h1");
    const titulo = texto(h1).trim() || document.title;
    const zona = document.querySelector("main") || document.body;
    const ls = lineas(zona);
    const ini = Math.max(0, ls.indexOf(titulo));
    vacantes.set(enDetalle[1], {
      url: urlDe(enDetalle[1]), titulo, ...datos(ls.slice(ini, ini + 12), titulo, false),
      texto: ls.slice(ini).join("\n").slice(0, 28000),
    });
  } else {
    // Página de resultados: una tarjeta por vacante.
    const marcas = document.querySelectorAll('a[href*="/empleo/oferta/"], [id^="jobcard-"]');
    marcas.forEach((el) => {
      const id = [...idsDentro(el)][0];
      if (!id || vacantes.has(id)) return;
      let card: Element = el;
      while (card.parentElement && card.parentElement !== document.body && idsDentro(card.parentElement).size <= 1
             && lineas(card.parentElement).join(" ").length < 2500) {
        card = card.parentElement;
      }
      const ls = lineas(card);
      if (!ls.length) return;
      const h = card.querySelector("h1, h2, h3, h4");
      const titulo = texto(h).trim() || lineas(el)[0] || ls[0];
      vacantes.set(id, { url: urlDe(id), titulo, ...datos(ls.length >= 3 ? ls : hojas(card), titulo, true), texto: ls.join("\n").slice(0, 4000) });
    });
  }

  if (!vacantes.size) {
    const enlaces = document.querySelectorAll("a").length;
    alert("busco_chamba: no encontré vacantes en esta página (" + enlaces + " enlaces revisados).\n\n"
      + "Abre una búsqueda de OCC con resultados o una vacante, espera a que cargue y vuelve a pulsar el botón.\n"
      + "Si sigue igual, manda a quien te ayuda esta dirección: " + location.href);
    return;
  }
  // Aviso en la página: confirma que el botón sí corrió.
  const aviso = document.createElement("div");
  aviso.textContent = "busco_chamba: enviando " + vacantes.size + " vacantes…";
  aviso.style.cssText = "position:fixed;top:12px;right:12px;z-index:2147483647;background:#2370cd;color:#fff;"
    + "padding:10px 16px;border-radius:8px;font:600 14px sans-serif;box-shadow:0 4px 14px rgba(0,0,0,.3)";
  document.body.appendChild(aviso);
  setTimeout(() => aviso.remove(), 5000);
  const destino = app + "/importar#" + encodeURIComponent(JSON.stringify([...vacantes.values()]));
  if (!window.open(destino, "_blank")) {
    aviso.textContent = "busco_chamba: tu navegador bloqueó la pestaña nueva; abriendo aquí…";
    location.href = destino;
  }
}

/** Código del marcador, listo para el atributo href. */
export function codigoBotonOCC(app: string): string {
  // try/catch: cualquier fallo se muestra en un aviso en lugar de quedar en silencio.
  return "javascript:" + encodeURIComponent(
    "void (function(){try{(" + leerOCC.toString() + ")(" + JSON.stringify(app) + ")}"
    + "catch(e){alert('busco_chamba: falló al leer la página: '+(e&&e.message||e)+'\\n'+location.href)}})()");
}

export type { VacanteOCC };
