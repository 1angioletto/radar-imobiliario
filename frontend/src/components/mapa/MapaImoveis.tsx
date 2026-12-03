"use client";

import "maplibre-gl/dist/maplibre-gl.css";
import * as maplibregl from "maplibre-gl";
import type { GeoJSONSource, MapLayerMouseEvent } from "maplibre-gl";
import { useTheme } from "next-themes";
import { useMemo, useRef, useState } from "react";
import Map, { Layer, NavigationControl, Popup, Source, type MapRef } from "react-map-gl/maplibre";
import { useAbrirImovel } from "@/components/imovel/useAbrirImovel";
import { classificacaoTom, moedaAbrev, pct } from "@/lib/format";
import type { PontoMapa } from "@/types";

// O bundler não resolve o worker do MapLibre 6 sozinho: ele é copiado para
// public/ no postinstall (package.json) e servido como arquivo estático.
maplibregl.setWorkerUrl("/maplibre-gl-worker.mjs");

// Cores fixas por tema (o canvas do mapa não lê variáveis CSS)
const CORES = {
  light: { forte: "#059669", media: "#d97706", fraca: "#64748b", sem: "#a0a9b8", cluster: "#0e1726", texto: "#ffffff", borda: "#ffffff" },
  dark: { forte: "#34d399", media: "#fbbf24", fraca: "#94a3b8", sem: "#5b6777", cluster: "#e6ebf2", texto: "#0b0f14", borda: "#0b0f14" },
};
const ESTILOS = {
  light: "https://basemaps.cartocdn.com/gl/positron-gl-style/style.json",
  dark: "https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json",
};

export default function MapaImoveis({ pontos }: { pontos: PontoMapa[] }) {
  const { resolvedTheme } = useTheme();
  const tema = resolvedTheme === "dark" ? "dark" : "light";
  const c = CORES[tema];
  const mapa = useRef<MapRef>(null);
  const { abrir } = useAbrirImovel();
  const [hover, setHover] = useState<PontoMapa | null>(null);

  const geojson = useMemo(
    () => ({
      type: "FeatureCollection" as const,
      features: pontos.map((p) => ({
        type: "Feature" as const,
        geometry: { type: "Point" as const, coordinates: [p.longitude, p.latitude] },
        properties: { id: p.id_imovel, tom: classificacaoTom(p.classificacao), score: p.score ?? 0 },
      })),
    }),
    [pontos],
  );
  const porId = useMemo(() => Object.fromEntries(pontos.map((p) => [p.id_imovel, p])), [pontos]);

  const inicial = useMemo(() => {
    if (!pontos.length) return { longitude: -47.67, latitude: -23.29, zoom: 11 };
    const lons = pontos.map((p) => p.longitude), lats = pontos.map((p) => p.latitude);
    return { bounds: [Math.min(...lons), Math.min(...lats), Math.max(...lons), Math.max(...lats)] as [number, number, number, number], fitBoundsOptions: { padding: 60, maxZoom: 14 } };
    // só no primeiro render: filtros novos não devem "pular" o mapa
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const onClick = async (e: MapLayerMouseEvent) => {
    const f = e.features?.[0];
    if (!f) return;
    if (f.properties?.cluster) {
      const src = mapa.current?.getSource("imoveis") as GeoJSONSource | undefined;
      const zoom = await src?.getClusterExpansionZoom(f.properties.cluster_id);
      const [lng, lat] = (f.geometry as GeoJSON.Point).coordinates;
      mapa.current?.easeTo({ center: [lng, lat], zoom: zoom ?? 14, duration: 500 });
    } else if (f.properties?.id) {
      abrir(String(f.properties.id));
    }
  };

  const onMove = (e: MapLayerMouseEvent) => {
    const f = e.features?.[0];
    mapa.current!.getCanvas().style.cursor = f ? "pointer" : "";
    setHover(f && !f.properties?.cluster ? porId[String(f.properties?.id)] ?? null : null);
  };

  return (
    <Map
      ref={mapa}
      mapLib={maplibregl}
      initialViewState={inicial}
      mapStyle={ESTILOS[tema]}
      style={{ width: "100%", height: "100%" }}
      interactiveLayerIds={["clusters", "pontos"]}
      onClick={onClick}
      onMouseMove={onMove}
      onMouseLeave={() => setHover(null)}
      attributionControl={{ compact: true }}
    >
      <NavigationControl position="top-right" showCompass={false} />
      <Source id="imoveis" type="geojson" data={geojson} cluster clusterRadius={42} clusterMaxZoom={14}>
        <Layer
          id="clusters" type="circle" filter={["has", "point_count"]}
          paint={{
            "circle-color": c.cluster, "circle-opacity": 0.88,
            "circle-radius": ["step", ["get", "point_count"], 16, 10, 21, 50, 27],
            "circle-stroke-width": 3, "circle-stroke-color": c.borda, "circle-stroke-opacity": 0.6,
          }}
        />
        <Layer
          id="cluster-qtd" type="symbol" filter={["has", "point_count"]}
          layout={{ "text-field": "{point_count_abbreviated}", "text-size": 12, "text-font": ["Open Sans Bold", "Arial Unicode MS Bold"] }}
          paint={{ "text-color": c.texto }}
        />
        <Layer
          id="pontos" type="circle" filter={["!", ["has", "point_count"]]}
          paint={{
            "circle-color": ["match", ["get", "tom"], "forte", c.forte, "media", c.media, "fraca", c.fraca, c.sem],
            "circle-radius": ["interpolate", ["linear"], ["get", "score"], 0, 5, 100, 10],
            "circle-stroke-width": 2, "circle-stroke-color": c.borda,
          }}
        />
      </Source>
      {hover && (
        <Popup longitude={hover.longitude} latitude={hover.latitude} closeButton={false} offset={12} anchor="bottom">
          <div className="w-52 p-3 text-xs">
            <p className="tabular text-base font-semibold">{moedaAbrev(hover.preco)}</p>
            <p className="mt-0.5 line-clamp-2 text-muted">{hover.titulo}</p>
            <p className="mt-1.5 flex justify-between">
              <span>{hover.bairro}</span>
              <span className="font-medium">score {Math.round(hover.score ?? 0)}{(hover.percentual_abaixo_mediana ?? 0) > 0 && ` · ↓${pct(hover.percentual_abaixo_mediana, 0)}`}</span>
            </p>
          </div>
        </Popup>
      )}
    </Map>
  );
}
