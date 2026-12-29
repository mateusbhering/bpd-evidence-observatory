import { toPng } from 'html-to-image';
import { slugifyFilename } from './formatters';

export interface ExportPngOptions {
  filename: string;
  pixelRatio?: number;
  backgroundColor?: string;
}

/**
 * Exports an editorial chart card DOM element as a crisp, self-contained high-DPI PNG.
 * Elements marked with `data-export-ignore="true"` (such as the download button itself)
 * are cleanly excluded from the exported graphic.
 */
export async function exportCardToPng(
  element: HTMLElement,
  options: ExportPngOptions
): Promise<void> {
  const defaultRatio =
    typeof window !== 'undefined' && window.innerWidth < 640 ? 2 : 3;
  const {
    filename,
    pixelRatio = defaultRatio,
    backgroundColor = '#FAF8F5',
  } = options;

  // Wait for fonts to finish loading so Fraunces & Plus Jakarta Sans render crisply
  if (document.fonts && document.fonts.ready) {
    await document.fonts.ready;
  }

  const filter = (node: HTMLElement): boolean => {
    if (node instanceof HTMLElement && node.dataset?.exportIgnore === 'true') {
      return false;
    }
    return true;
  };

  const renderOptions = {
    pixelRatio,
    backgroundColor,
    cacheBust: false,
    filter,
    style: {
      boxShadow: 'none',
      transform: 'none',
    },
  };

  let dataUrl: string;
  try {
    dataUrl = await toPng(element, renderOptions);
  } catch {
    // Fallback if cross-origin stylesheet font embedding fails in strict browsers
    dataUrl = await toPng(element, {
      ...renderOptions,
      skipFonts: true,
    });
  }

  const safeName = slugifyFilename(filename) || 'observatorio-tpb-grafico';
  const link = document.createElement('a');
  link.download = `${safeName}.png`;
  link.href = dataUrl;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
}
