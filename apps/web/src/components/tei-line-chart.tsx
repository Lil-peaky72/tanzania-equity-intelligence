"use client";

import { AreaSeries, createChart, type IChartApi, type ISeriesApi, type Time } from "lightweight-charts";
import { useEffect, useRef } from "react";

export interface TEILineChartPoint {
  time: Time;
  value: number;
}

interface TEILineChartProps {
  data: readonly TEILineChartPoint[];
  height?: number;
  ariaLabel: string;
  lineColor?: string;
  valueFormatter?: (value: number) => string;
  timeFormatter?: (time: Time) => string;
  unavailableMessage?: string;
}

export function TEILineChart({
  data,
  height = 230,
  ariaLabel,
  lineColor = "#177c71",
  valueFormatter,
  timeFormatter,
  unavailableMessage = "Chart data unavailable",
}: TEILineChartProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const chartRef = useRef<IChartApi | null>(null);
  const seriesRef = useRef<ISeriesApi<"Area"> | null>(null);

  useEffect(() => {
    const container = containerRef.current;
    if (!container) return;

    const chart = createChart(container, {
      width: container.clientWidth,
      height,
      layout: {
        background: { color: "#ffffff" },
        textColor: "#6f8184",
        fontFamily: "Cascadia Code, Consolas, monospace",
        fontSize: 10,
      },
      grid: {
        vertLines: { color: "#eef2f0" },
        horzLines: { color: "#eef2f0" },
      },
      rightPriceScale: {
        borderColor: "#e5ebeb",
      },
      timeScale: {
        borderColor: "#e5ebeb",
        timeVisible: false,
        secondsVisible: false,
        rightOffset: 2,
        tickMarkFormatter: timeFormatter
          ? (time: Time) => timeFormatter(time)
          : undefined,
      },
      crosshair: {
        vertLine: { color: "#9db9b2", labelBackgroundColor: "#177c71" },
        horzLine: { color: "#9db9b2", labelBackgroundColor: "#177c71" },
      },
      localization: valueFormatter || timeFormatter
        ? {
            ...(valueFormatter ? { priceFormatter: valueFormatter } : {}),
            ...(timeFormatter ? { timeFormatter } : {}),
          }
        : undefined,
    });

    const series = chart.addSeries(AreaSeries, {
      lineColor,
      lineWidth: 2,
      topColor: "rgba(23, 124, 113, 0.24)",
      bottomColor: "rgba(23, 124, 113, 0.02)",
      crosshairMarkerRadius: 4,
      priceLineVisible: false,
      lastValueVisible: true,
    });
    chartRef.current = chart;
    seriesRef.current = series;

    const resizeObserver = new ResizeObserver(() => {
      chart.applyOptions({ width: container.clientWidth });
    });
    resizeObserver.observe(container);

    return () => {
      resizeObserver.disconnect();
      chart.remove();
      chartRef.current = null;
      seriesRef.current = null;
    };
  }, [height, lineColor, timeFormatter, valueFormatter]);

  useEffect(() => {
    if (!seriesRef.current || !chartRef.current) return;
    seriesRef.current.setData(data.map((point) => ({ time: point.time, value: point.value })));
    chartRef.current.timeScale().fitContent();
  }, [data]);

  if (data.length === 0) {
    return (
      <div className="tei-chart-unavailable" style={{ height }} role="status">
        {unavailableMessage}
      </div>
    );
  }

  return (
    <div
      ref={containerRef}
      aria-label={ariaLabel}
      className="tei-line-chart"
      role="img"
      style={{ height, width: "100%" }}
    />
  );
}
