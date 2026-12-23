/** Formulas as SVG images: inside a line of text, or on their own line. One that can't be drawn shows its source. */
import type { ReactNode } from "react";
import { PixelRatio, Platform, useWindowDimensions, View } from "react-native";
import { Image } from "expo-image";
import { Text } from "@/tw";
import { useColors } from "@/theme/colors";
import { mathSvg, svgUri, type MathNode, type MathSvg } from "./math";

const MONO = Platform.select({ android: "monospace", ios: "Menlo", default: "monospace" });

function Source({ node }: { node: MathNode }) {
  return <Text style={{ fontFamily: MONO }}>{node.tex}</Text>;
}

function Formula({ svg, em, scale = 1 }: { svg: MathSvg; em: number; scale?: number }) {
  const color = useColors().ink;
  const width = svg.width * em * scale;
  const height = svg.height * em * scale;
  const density = PixelRatio.get();
  return <Image source={{ uri: svgUri(svg, color, width * density, height * density) }} contentFit="contain" accessible={false} style={{ width, height }} />;
}

/** `size` is the font size of the text around the formula. */
export function InlineMath({ node, size }: { node: MathNode; size: number }) {
  const { width: screen, fontScale } = useWindowDimensions();
  const svg = mathSvg(node.tex, false);
  if (!svg) return <Source node={node} />;
  const em = size * fontScale;
  // A line of text can't scroll sideways, so a very wide formula is made smaller.
  const scale = Math.min(1, (screen - 72) / (svg.width * em));
  return (
    <View style={{ width: svg.width * em * scale, height: svg.height * em * scale, transform: [{ translateY: svg.depth * em * scale }] }}>
      <Formula svg={svg} em={em} scale={scale} />
    </View>
  );
}

/** `scroller` wraps the formula so that a wide one can be moved sideways. */
export function MathBlock({ node, size, scroller }: { node: MathNode; size: number; scroller: (children: ReactNode) => ReactNode }) {
  const { fontScale } = useWindowDimensions();
  const svg = mathSvg(node.tex, true);
  return (
    <View accessible accessibilityLabel={`Formula: ${node.text}`}>
      {scroller(svg ? <Formula svg={svg} em={size * fontScale} /> : <Text className="text-[14px] leading-[22px] text-ink"><Source node={node} /></Text>)}
    </View>
  );
}
