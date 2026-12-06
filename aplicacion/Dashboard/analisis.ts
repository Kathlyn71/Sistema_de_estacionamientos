// seccion de analisis del dashboard: lee la api de persistencia y dibuja los resultados
// va dentro de una funcion para no chocar con las variables de app.ts
(function () {
  // direccion de la api; se puede cambiar con ?api=http://ip:5000 en la url
  const params = new URLSearchParams(window.location.search);
  const API_URL: string = params.get("api") || "http://127.0.0.1:5000";
  const CADA_MS = 10000;

  const raiz = document.getElementById("analisis");
  if (!raiz) {
    return;
  }
  const contenedor: HTMLElement = raiz;

  // ---------- ayudas para crear elementos (textContent evita inyectar html) ----------

  function el(etiqueta: string, clase?: string, texto?: string): HTMLElement {
    const e = document.createElement(etiqueta);
    if (clase) {
      e.className = clase;
    }
    if (texto !== undefined) {
      e.textContent = texto;
    }
    return e;
  }

  function dato(valor: number | null | undefined, sufijo: string): string {
    return valor === null || valor === undefined ? "—" : valor + sufijo;
  }

  // 135 min -> "2 h 15 min"
  function duracion(min: number | null | undefined): string {
    if (min === null || min === undefined) {
      return "—";
    }
    const total = Math.round(min);
    if (total < 60) {
      return total + " min";
    }
    return Math.floor(total / 60) + " h " + (total % 60) + " min";
  }

  function hora(h: number | null | undefined): string {
    if (h === null || h === undefined) {
      return "—";
    }
    return (h < 10 ? "0" : "") + h + ":00";
  }

  function tarjeta(titulo: string, valor: string, nota: string): HTMLElement {
    const t = el("div", "an-card");
    t.appendChild(el("span", "an-card-label", titulo));
    t.appendChild(el("span", "an-card-value", valor));
    t.appendChild(el("span", "an-card-note", nota));
    return t;
  }

  function tabla(columnas: string[], filas: string[][]): HTMLElement {
    const caja = el("div", "an-table-wrap");
    const t = el("table", "an-table");
    const cabeza = el("tr");
    columnas.forEach(function (c) {
      cabeza.appendChild(el("th", "", c));
    });
    t.appendChild(cabeza);
    filas.forEach(function (f) {
      const tr = el("tr");
      f.forEach(function (c) {
        tr.appendChild(el("td", "", c));
      });
      t.appendChild(tr);
    });
    if (filas.length === 0) {
      const tr = el("tr");
      const td = el("td", "an-empty", "Sin datos todavía");
      td.setAttribute("colspan", String(columnas.length));
      tr.appendChild(td);
      t.appendChild(tr);
    }
    caja.appendChild(t);
    return caja;
  }

  // barras horizontales: etiqueta, barra y valor
  function barras(items: { texto: string; valor: number; etiqueta: string; destacada?: boolean }[]): HTMLElement {
    const caja = el("div", "an-bars");
    let maximo = 0;
    items.forEach(function (i) {
      maximo = Math.max(maximo, i.valor);
    });
    items.forEach(function (i) {
      const fila = el("div", "an-bar-row");
      fila.appendChild(el("span", "an-bar-label", i.texto));
      const pista = el("div", "an-bar-track");
      const barra = el("div", i.destacada ? "an-bar an-bar--peak" : "an-bar");
      barra.style.width = (maximo > 0 ? (100 * i.valor) / maximo : 0) + "%";
      pista.appendChild(barra);
      fila.appendChild(pista);
      fila.appendChild(el("span", "an-bar-value", i.etiqueta));
      caja.appendChild(fila);
    });
    return caja;
  }

  // columnas verticales para las 24 horas
  function columnas24(horas: any[], pico: number | null): HTMLElement {
    const caja = el("div", "an-cols");
    let maximo = 0;
    horas.forEach(function (h) {
      maximo = Math.max(maximo, h.llegadas);
    });
    horas.forEach(function (h) {
      const col = el("div", "an-col");
      col.title = hora(h.hora) + ": " + h.llegadas + " llegadas, ocupación " + dato(h.ocupacion, " %");
      const barra = el("div", h.hora === pico ? "an-col-bar an-bar--peak" : "an-col-bar");
      barra.style.height = (maximo > 0 ? (100 * h.llegadas) / maximo : 0) + "%";
      col.appendChild(el("span", "an-col-num", h.llegadas > 0 ? String(h.llegadas) : ""));
      col.appendChild(barra);
      col.appendChild(el("span", "an-col-hour", h.hora % 3 === 0 ? String(h.hora) : ""));
      caja.appendChild(col);
    });
    return caja;
  }

  function bloque(titulo: string, ayuda: string, contenido: HTMLElement): HTMLElement {
    const b = el("div", "an-block");
    b.appendChild(el("h3", "an-block-title", titulo));
    if (ayuda) {
      b.appendChild(el("p", "an-block-help", ayuda));
    }
    b.appendChild(contenido);
    return b;
  }

  // ---------- dibujo de toda la seccion ----------

  function dibujar(datos: any): void {
    const g = datos.general;
    const p = datos.permanencia;
    const d = datos.demanda;
    const o = datos.ocupacion;

    contenedor.textContent = "";

    // encabezado y aviso de datos simulados
    const cab = el("div", "lot-toolbar");
    cab.appendChild(el("h2", "lot-heading", "Análisis de uso"));
    cab.appendChild(
      el("span", "an-range", g.desde ? "Datos de " + g.desde + " a " + g.hasta + " (hora de Panamá)" : "Sin datos")
    );
    contenedor.appendChild(cab);

    if (g.simulados) {
      contenedor.appendChild(
        el("div", "an-warning", "Estos datos son SIMULADOS (modo de prueba). No corresponden a vehículos reales.")
      );
    }

    // tarjetas principales
    const tarjetas = el("div", "an-cards");
    tarjetas.appendChild(tarjeta("Permanencia promedio", duracion(p.promedio_min), p.estadias + " estadías completas"));
    tarjetas.appendChild(tarjeta("Mediana", duracion(p.mediana_min), "mín " + duracion(p.minimo_min) + " · máx " + duracion(p.maximo_min)));
    tarjetas.appendChild(tarjeta("Hora de mayor demanda", hora(d.hora_pico), "hora con más llegadas"));
    tarjetas.appendChild(tarjeta("Hora más ocupada", hora(d.hora_mas_ocupada), "mayor % de ocupación · menor: " + hora(d.hora_valle)));
    tarjetas.appendChild(tarjeta("Ocupación ahora", dato(g.ocupacion_actual, " %"), g.ocupados_ahora + " de " + g.espacios + " espacios"));
    tarjetas.appendChild(tarjeta("Llegadas", String(d.llegadas), g.dias + " días con datos"));
    contenedor.appendChild(tarjetas);

    const rejilla = el("div", "an-grid");

    // demanda por hora
    rejilla.appendChild(
      bloque("Llegadas por hora del día", "Cuántos vehículos llegaron en cada hora. En naranja, la hora pico.", columnas24(d.por_hora, d.hora_pico))
    );

    // distribucion de permanencia
    rejilla.appendChild(
      bloque(
        "Tiempo de permanencia",
        "Cuánto tiempo estuvo estacionado cada vehículo.",
        barras(
          p.distribucion.map(function (r: any) {
            return { texto: r.rango, valor: r.cantidad, etiqueta: String(r.cantidad) };
          })
        )
      )
    );

    // ocupacion por piso
    rejilla.appendChild(
      bloque(
        "Ocupación por piso",
        "Porcentaje del tiempo que el piso estuvo ocupado.",
        barras(
          o.por_piso.map(function (x: any) {
            return { texto: "Piso " + x.piso, valor: x.ocupacion || 0, etiqueta: dato(x.ocupacion, " %") };
          })
        )
      )
    );

    // rotacion por espacio
    rejilla.appendChild(
      bloque(
        "Uso por espacio",
        "Espacio más usado: " + (o.mas_usada || "—") + " · menos usado: " + (o.menos_usada || "—"),
        tabla(
          ["Espacio", "Piso", "Ocupación", "Estadías", "Por día", "Permanencia", "Ahora"],
          o.por_plaza.map(function (x: any) {
            return [x.plaza, String(x.piso), dato(x.ocupacion, " %"), String(x.estadias), String(x.por_dia), duracion(x.permanencia_promedio), x.estado_actual];
          })
        )
      )
    );

    // vehiculos estacionados ahora
    rejilla.appendChild(
      bloque(
        "Estacionados ahora",
        "Tiempo que llevan en el espacio.",
        tabla(
          ["Espacio", "Piso", "Desde", "Lleva"],
          p.en_curso.map(function (x: any) {
            return [x.plaza, String(x.piso), x.desde, duracion(x.minutos)];
          })
        )
      )
    );

    // ultimas salidas
    rejilla.appendChild(
      bloque(
        "Últimas estadías",
        "Los últimos vehículos que salieron.",
        tabla(
          ["Espacio", "Entró", "Salió", "Permanencia"],
          p.ultimas.map(function (x: any) {
            return [x.plaza, x.inicio, x.fin, duracion(x.minutos)];
          })
        )
      )
    );

    contenedor.appendChild(rejilla);
  }

  function mostrarError(): void {
    contenedor.textContent = "";
    const cab = el("div", "lot-toolbar");
    cab.appendChild(el("h2", "lot-heading", "Análisis de uso"));
    contenedor.appendChild(cab);
    contenedor.appendChild(el("div", "an-warning", "Sin conexión con la API de análisis (" + API_URL + "). Inicia persistencia/api.py."));
  }

  function actualizar(): void {
    fetch(API_URL + "/analisis")
      .then(function (r) {
        if (!r.ok) {
          throw new Error("estado " + r.status);
        }
        return r.json();
      })
      .then(dibujar)
      .catch(mostrarError);
  }

  actualizar();
  window.setInterval(actualizar, CADA_MS);
})();
