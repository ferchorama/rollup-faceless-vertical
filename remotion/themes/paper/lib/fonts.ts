/**
 * Type system for the A cut.
 *
 * Barlow Condensed 700/800 carries everything that is shouted or counted (headlines,
 * numerals, table years, stamp lettering). Barlow 500 carries everything that is read
 * (kickers, labels, decks, captions). Playfair Display is reserved for **quoted speech only** —
 * the house format in `references/quoting.md` calls for a serif, and keeping it exclusive is
 * what makes a quotation read as a different kind of object from the page around it.
 */
import {loadFont as loadBarlow} from '@remotion/google-fonts/Barlow';
import {loadFont as loadBarlowCondensed} from '@remotion/google-fonts/BarlowCondensed';
import {loadFont as loadPlayfair} from '@remotion/google-fonts/PlayfairDisplay';

const barlow = loadBarlow('normal', {
	weights: ['400', '500', '600', '700'],
	subsets: ['latin'],
});

const condensed = loadBarlowCondensed('normal', {
	weights: ['600', '700', '800'],
	subsets: ['latin'],
});

const playfair = loadPlayfair('normal', {
	weights: ['500', '600', '700'],
	subsets: ['latin'],
});

export const FONT = {
	/** headlines, table years, stamps */
	head: condensed.fontFamily,
	/** numerals */
	num: condensed.fontFamily,
	/** body, labels, kickers */
	body: barlow.fontFamily,
	/** burned-in captions — condensed so four words fit the measure */
	caption: condensed.fontFamily,
	/** quoted speech only */
	quote: `${playfair.fontFamily}, Georgia, 'Times New Roman', serif`,
} as const;

export const WEIGHT = {
	body: 500,
	bodyBold: 700,
	head: 800,
	headMid: 700,
	num: 800,
} as const;
