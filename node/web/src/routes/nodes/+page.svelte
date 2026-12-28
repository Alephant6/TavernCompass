<script lang="ts">
	import { page } from '$app/state';
	import { t, ts, words } from '#lib/i18n.ts';
	import { count } from '#lib/format.ts';
	import Download from '#lib/components/Download.svelte';
	import Stat from '#lib/components/Stat.svelte';
	import { CONFIG, DEFAULT_SITE, NODE_README, PROTOCOL, RELEASES } from '#lib/links.ts';
	import type { PageData } from './$types';

	let { data }: { data: PageData } = $props();
	const totals = $derived(data.nodes.totals);
	const day = (time: number) => new Date(time * 1000).toLocaleDateString('sv');
	const origin = $derived(page.url.origin);
	const isDefault = $derived(origin === DEFAULT_SITE);

	// For people writing their own client; the formats are in docs/protocol.md.
	const API: [string, string][] = [
		['GET /api/v4/node.bin', t('站名、数据量、同步的社区站、每本账签了名的账头')],
		['GET /api/v4/chain/{key}/{stream}/{page}-{n}.bin', t('一本账的哈希链，每页 256 包')],
		['GET /api/v4/items/{key}/{stream}/{tile}/{a}-{b}.bin', t('账里的一包数据（压缩好的二进制），永远不变')],
		['POST /api/v4/push/{stream}', t('提交对局、操作记录或签了名的攻略和赞（压缩好的二进制）')],
		['POST /api/v4/announce', t('介绍知道的社区站（社区站也报上自己的网址），核对后加入同步')],
		['GET /release/latest.json', t('浮窗最新发布的镜像：签了名的清单，里面写着压缩包的文件名')]
	];
	// Texts with a file name, a setting or a link inside.
	const install = words(
		t(
			'酒馆罗盘是炉石传说酒馆战棋的开源浮窗（Windows 和 Mac）：出牌建议、致命提醒、战斗模拟、对手阵容、流派攻略提示，不用另装 Python。下载后解压。 Windows：双击文件夹里的 {x}。 Mac（M 系列芯片）：把它拖进“应用程序”再打开，第一次要到“系统设置”的“隐私与安全性”里点“仍要打开”。'
		)
	);
	const connected = words(
		t('浮窗默认就连本站，社区攻略和统计会自动同步过来。不想连，在浮窗的 {x} 里写 {y}。')
	);
	const connect = words(t('浮窗默认连 {x}。要同时连本站，在 {y} 里写：'));
	const upload = words(
		t(
			'装上浮窗，你打的每一局就会匿名算进英雄统计和攻略评级，也帮出牌 AI 学习。上传的记录不带昵称、账号和具体时间， 也不带任何能把你的几局连到一起的东西。不想上传，在浮窗的 {x} 里写 {y}。'
		)
	);
	const write = words(
		t(
			'点右上角“{x}”，或在别人的攻略上点“改进这篇”。攻略会传到所有社区站和浮窗，评级看走这个流派的人实际打到第几名。'
		)
	);
</script>

<svelte:head><title>{t('关于本站')} · {ts(data.site.name)}</title></svelte:head>

<section class="head">
	<p class="eyebrow">{t('关于本站')}</p>
	<h1>{ts(data.site.name)}</h1>
	<p class="sub">
		{t('酒馆罗盘浮窗的社区站：玩家写的流派攻略，按真实对局算出的攻略评级，英雄和卡牌统计')}
	</p>
</section>

<div class="panel tiles">
	<Stat label={t('对局记录')} value={count(totals.games)} sub={t('玩家匿名上传，同一局可能有几份')} />
	<Stat label={t('攻略')} value={count(totals.guides)} sub={t('含已淘汰的')} />
	<Stat label={t('同步的社区站')} value={totals.peers} />
</div>

<div class="cols">
	<section class="panel block">
		<h2 class="section-title">{t('怎么参与')}</h2>
		<ol class="steps">
			<li>
				<h3>{t('装上浮窗')}</h3>
				<p>
					{install[0]}<code>{t('酒馆罗盘.exe')}</code>{install[1]}
				</p>
				<p class="row">
					<Download release={data.release} gold other /><a class="link" href={RELEASES}>
						{t('GitHub 发布页')}
					</a>
				</p>
			</li>
			<li>
				<h3>{t('连上本站')}</h3>
				{#if isDefault}
					<p>
						{connected[0]}<code>config.json</code>{connected[1]}<code>"nodes": []</code>{connected[2]}
					</p>
				{:else}
					<p>
						{connect[0]}<a class="link" href={DEFAULT_SITE}>
							{DEFAULT_SITE.replace('https://', '')}
						</a>{connect[1]}<code>{CONFIG}</code>{connect[2]}
					</p>
					<pre><code>"nodes": ["{DEFAULT_SITE}", "{origin}"]</code></pre>
				{/if}
			</li>
			<li>
				<h3>{t('你的对局')} <span class="faint">{t('默认匿名上传')}</span></h3>
				<p>
					{upload[0]}<code>config.json</code>{upload[1]}<code>"share_enabled": false</code>{upload[2]}
				</p>
				<p class="faint">
					{t('想先看会传什么：在浮窗的文件夹里运行')} <code>run-console.bat --share-preview</code>
				</p>
			</li>
			<li>
				<h3>{t('写攻略')}</h3>
				<p>
					{write[0]}<a class="link" href="/guides/new">
						{t('发布攻略')}
					</a>{write[1]}
				</p>
			</li>
		</ol>
	</section>

	<section class="panel block">
		<h2 class="section-title">{t('数据归谁')}</h2>
		<ul class="how dots">
			<li>
				{t(
					'没有中心服务器：每个社区站都存着一份完整数据，每个浮窗也存着全部攻略和最近的对局，互相同步，只补自己缺的'
				)}
			</li>
			<li>
				{t(
					'每个社区站把自己收下的数据按顺序记成一本账，每一包的哈希值都接着前一包，再签上名：谁转手都改不了、删不掉，也冒充不了别人'
				)}
			</li>
			<li>{t('同一个站给不同的人看两本不同的账，一对就露馅，它的账从此没人再收')}</li>
			<li>
				{t(
					'谁收的谁担保：站长自己选的站、和那些站的站长选的站，数据全算；自动找到的陌生站，加起来最多占四分之一，赞不算'
				)}
			</li>
			<li>{t('本站关了，数据还在别的社区站和每个玩家的电脑上')}</li>
			<li>{t('站长只能在自己的站上下架攻略、屏蔽捣乱的人，删不掉别处的副本')}</li>
		</ul>

		<h2 class="section-title gap">{t('同步的社区站')}</h2>
		{#if data.nodes.peers.length}
			<table class="pt">
				<thead><tr><th>{t('社区站')}</th><th>{t('上次同步')}</th><th>{t('状态')}</th></tr></thead>
				<tbody>
					{#each data.nodes.peers as p (p.url)}
						<tr>
							<td class="url">{p.url}</td>
							<td class="num faint">{p.checked ?? '—'}</td>
							<td>
								{#if p.error}<span class="bad" title={p.error}>{t('连不上')}</span>{:else if p.checked}<span
										class="ok"
									>
										{t('正常')}
									</span>{:else}<span class="faint">{t('还没同步')}</span>{/if}
							</td>
						</tr>
					{/each}
				</tbody>
			</table>
		{:else}
			<p class="faint">{t('本站还没有和别的社区站同步')}</p>
		{/if}

		<h2 class="section-title gap">{t('本站存着的账')}</h2>
		<div class="scroll">
			<table class="pt">
				<thead>
					<tr>
						<th>{t('谁的')}</th><th class="r">{t('对局')}</th><th class="r">{t('操作记录')}</th>
						<th class="r">{t('攻略和赞')}</th><th>{t('记到')}</th><th>{t('算多少')}</th>
					</tr>
				</thead>
				<tbody>
					{#each data.nodes.logs as l (l.key)}
						<tr>
							<td class="url">
								{#if l.own}{t('本站')}{:else if l.url}{l.url.replace('https://', '')}{/if}
								<code>{l.key}</code>
							</td>
							<td class="num r">{count(l.game)}</td>
							<td class="num r">{count(l.trace)}</td>
							<td class="num r">{count(l.post)}</td>
							<td class="num faint">{day(l.time)}</td>
							<td>
								{#if l.vouched}<span class="ok">{t('全算')}</span>{:else}<span
										class="faint"
										title={t('自动找到的站，没有人担保：和别的这样的站加起来最多占四分之一')}
									>
										{t('限量')}
									</span>{/if}
							</td>
						</tr>
					{/each}
				</tbody>
			</table>
		</div>

		<h2 class="section-title gap">{t('自己开一个社区站')}</h2>
		<p class="lead">
			{t(
				'任何人都能开，一台小服务器就够。开起来以后自动和本站互相同步，第一次同步就会拿到本站的全部数据；写上自己的网址，别的社区站和浮窗也会自己找到它；不写的话，同时连着它和本站的浮窗也会把它介绍给本站。以后的新版本它自己会换上。'
			)}
		</p>
		<pre><code
				>docker build -f node/Dockerfile -t compassnode .
docker run -d --restart unless-stopped -p 127.0.0.1:8000:8000 -v compassnode-data:/data \
  -e COMPASSNODE_PEERS={origin} -e COMPASSNODE_URL={t('https://你的网址')} compassnode</code
			></pre>
		<p class="faint">
			{t('在 TavernCompass 源码的根目录里运行 详见')} <a class="link" href={NODE_README}>{t('开站说明')}</a>
		</p>
	</section>
</div>

<details class="panel block api">
	<summary>{t('给开发者：开放接口')}</summary>
	<p class="faint">{t('数据格式见')} <a class="link" href={PROTOCOL}>docs/protocol.md</a></p>
	<dl>
		{#each API as [path, what] (path)}
			<div>
				<dt><code>{path}</code></dt>
				<dd>{what}</dd>
			</div>
		{/each}
	</dl>
</details>

<style>
	.head {
		margin-bottom: 1rem;
	}
	h1 {
		margin: 0.1rem 0 0.2rem;
		font-size: 30px;
		font-weight: 750;
		letter-spacing: 0.04em;
	}
	.sub {
		margin: 0;
		color: var(--color-dim);
		font-size: 13.5px;
		white-space: pre-wrap;
	}
	.tiles {
		display: grid;
		grid-template-columns: repeat(3, 1fr);
		gap: 1rem;
		padding: 0.9rem 1.2rem;
		margin-bottom: 1rem;
	}
	.cols {
		display: grid;
		grid-template-columns: 1fr 1fr;
		gap: 1rem;
		align-items: start;
	}
	.block {
		padding: 1rem 1.1rem;
		min-width: 0;
	}
	.block h2 {
		margin: 0 0 0.7rem;
	}
	.gap {
		margin-top: 1.4rem !important;
	}
	.faint {
		color: var(--color-faint);
		font-size: 13px;
	}
	.pt {
		width: 100%;
		border-collapse: collapse;
		font-size: 13.5px;
	}
	.pt th {
		text-align: left;
		font-weight: 500;
		font-size: 12.5px;
		color: var(--color-faint);
		padding: 0.3rem 0.4rem;
		border-bottom: 1px solid var(--color-line);
	}
	.pt td {
		padding: 0.4rem;
		border-bottom: 1px solid var(--color-grid);
	}
	.scroll {
		overflow-x: auto;
	}
	.pt .r {
		text-align: right;
	}
	.url {
		overflow-wrap: anywhere;
	}
	.url code {
		white-space: nowrap;
	}
	.ok {
		color: var(--color-ok);
	}
	.bad {
		color: var(--color-alert);
	}
	.how {
		margin: 0;
		padding-left: 1.1rem;
		color: var(--color-dim);
		font-size: 13.5px;
		white-space: pre-wrap;
		display: grid;
		gap: 0.3rem;
	}
	.lead {
		margin: 0 0 0.4rem;
		color: var(--color-dim);
		font-size: 13.5px;
		white-space: pre-wrap;
	}
	pre {
		margin: 0 0 0.8rem;
		padding: 0.7rem 0.8rem;
		background: var(--color-well);
		border: 1px solid var(--color-grid);
		border-radius: 8px;
		overflow-x: auto;
		font-size: 13px;
		line-height: 1.6;
	}
	.steps {
		margin: 0;
		padding: 0;
		list-style: none;
		counter-reset: step;
		display: grid;
		grid-template-columns: minmax(0, 1fr);
		gap: 1.1rem;
	}
	.steps li {
		counter-increment: step;
		position: relative;
		padding-left: 2.1rem;
		color: var(--color-dim);
		font-size: 13.5px;
	}
	.steps li::before {
		content: counter(step);
		position: absolute;
		left: 0;
		top: 0.1rem;
		width: 1.45rem;
		height: 1.45rem;
		border-radius: 50%;
		display: grid;
		place-items: center;
		font-size: 12.5px;
		font-weight: 700;
		color: var(--color-gold);
		border: 1px solid var(--color-gold-soft);
	}
	.steps h3 {
		margin: 0 0 0.25rem;
		font-size: 15px;
		color: var(--color-ink);
	}
	.steps p {
		margin: 0 0 0.45rem;
	}
	.steps pre {
		margin-bottom: 0.3rem;
	}
	.row {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		gap: 0.5rem 1rem;
	}
	.api {
		margin-top: 1rem;
	}
	.api summary {
		cursor: pointer;
		font-weight: 600;
		color: var(--color-dim);
	}
	.api[open] summary {
		margin-bottom: 0.6rem;
	}
	.api dl {
		margin: 0.6rem 0 0;
		display: grid;
		grid-template-columns: max-content 1fr;
		gap: 0.35rem 1.2rem;
		font-size: 13.5px;
	}
	.api dl div {
		display: contents;
	}
	.api dt code {
		color: var(--color-gold);
	}
	.api dd {
		margin: 0;
		color: var(--color-dim);
	}
	@media (max-width: 860px) {
		.cols {
			grid-template-columns: 1fr;
		}
		.tiles {
			grid-template-columns: repeat(2, 1fr);
		}
		.api dl {
			grid-template-columns: 1fr;
			gap: 0.1rem;
		}
		.api dd {
			margin-bottom: 0.5rem;
		}
		h1 {
			font-size: 26px;
		}
	}
</style>
