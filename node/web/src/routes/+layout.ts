import { get, release } from '#lib/api.ts';
import { english, setNames, type Names } from '#lib/i18n.ts';
import type { Site } from '#lib/types.ts';
import type { LayoutLoad } from './$types';

// A single-page app: the node serves the same shell for every page path and the data from
// /api/web/.
export const ssr = false;
export const prerender = false;

export const load: LayoutLoad = async ({ fetch }) => {
	const [site, rel] = await Promise.all([
		get<Site>(fetch, 'site'),
		release(fetch),
		english ? get<Names>(fetch, 'names').then(setNames) : null
	]);
	return { site, release: rel };
};
