// Play every project card in a fresh test game and record what it actually did to its player.
//
// The bot's data/behavior.json comes from the cards' declarative `behavior` blocks, which miss
// everything a card does in custom code: Noctis City's entry is "+3 M€ production" with no energy
// cost and no city, and 253 project cards have no entry at all. This plays each card for real
// (server rules, default choices) and diffs the player and board before/after.
//
// Run from the server checkout (needs its test helpers):
//   cp C:/tm-bot/tools/probe_card_effects.ts C:/tmsrc/tmbot_probe.ts
//   cd C:/tmsrc && npx tsx tmbot_probe.ts C:/tm-bot/data/probed_effects.json
import './tests/testing/setup';  // fake database, as in the server's own tests
import {testGame} from './tests/TestGame';
import {runAllActions, setTemperature, setOxygenLevel, setVenusScaleLevel} from './tests/TestingUtils';
import {TestPlayer} from './tests/TestPlayer';
import {newProjectCard} from './src/server/createCard';
import {CardName} from './src/common/cards/CardName';
import {CardType} from './src/common/cards/CardType';
import {SelectSpace} from './src/server/inputs/SelectSpace';
import {OrOptions} from './src/server/inputs/OrOptions';
import {SelectCard} from './src/server/inputs/SelectCard';
import {SelectAmount} from './src/server/inputs/SelectAmount';
import {SelectPlayer} from './src/server/inputs/SelectPlayer';
import {AndOptions} from './src/server/inputs/AndOptions';
import {SelectColony} from './src/server/inputs/SelectColony';
import {MoonExpansion} from './src/server/moon/MoonExpansion';
import {TileType} from './src/common/TileType';
import {IGame} from './src/server/IGame';
import {PlayerInput} from './src/server/PlayerInput';

const RES = ['megacredits', 'steel', 'titanium', 'plants', 'energy', 'heat'] as const;

function snapshot(game: IGame, p: TestPlayer) {
  const prod: Record<string, number> = {};
  const stock: Record<string, number> = {};
  for (const r of RES) {
    prod[r] = (p.production as any)[r];
    stock[r] = (p.stock as any)[r];
  }
  const tiles: Record<string, number> = {};
  for (const s of game.board.spaces) {
    if (s.player === p && s.tile !== undefined) {
      const t = TileType[s.tile.tileType] ?? String(s.tile.tileType);
      tiles[t] = (tiles[t] ?? 0) + 1;
    }
  }
  let moon = {habitat: 0, mining: 0, logistic: 0};
  const moonTiles: Record<string, number> = {};
  if (game.gameOptions.moonExpansion) {
    const md = MoonExpansion.moonData(game);
    moon = {habitat: md.habitatRate, mining: md.miningRate, logistic: md.logisticRate};
    for (const s of md.moon.spaces) {
      if (s.player === p && s.tile !== undefined) {
        const t = TileType[s.tile.tileType] ?? String(s.tile.tileType);
        moonTiles[t] = (moonTiles[t] ?? 0) + 1;
      }
    }
  }
  let colonies = 0;
  for (const c of game.colonies) colonies += c.colonies.filter((id) => id === p.id).length;
  return {
    prod, stock, tr: p.terraformRating,
    temperature: game.getTemperature(), oxygen: game.getOxygenLevel(),
    oceans: game.board.getOceanSpaces().length, venus: game.getVenusScaleLevel(),
    moon, tiles, moonTiles, hand: p.cardsInHand.length, colonies,
    fleet: p.colonies.getFleetSize(),
  };
}

// Answer whatever the card asks with a neutral default. Anything but a space choice is a real
// decision, so the result is flagged and its numbers are only one of the possible outcomes.
function answer(input: PlayerInput, choices: Array<string>): PlayerInput | undefined {
  if (input instanceof SelectSpace) {
    // a space with no placement bonus, so the board's bonus isn't counted as the card's effect
    return input.cb(input.spaces.find((s) => s.bonus.length === 0) ?? input.spaces[0]);
  }
  choices.push(input.constructor.name);
  if (input instanceof OrOptions) return input.options[0].cb(undefined);
  if (input instanceof SelectCard) return input.cb(input.cards.slice(0, Math.max(1, input.config.min ?? 1)));
  if (input instanceof SelectAmount) return input.cb(input.max);
  if (input instanceof SelectPlayer) return input.cb(input.players[0]);
  if (input instanceof SelectColony) return input.cb(input.colonies[0]);
  if (input instanceof AndOptions) {
    for (const o of input.options) answer(o, choices);
    return input.cb(undefined);
  }
  throw new Error('unhandled input ' + input.constructor.name);
}

function probe(name: CardName, turmoil: boolean) {
  const card = newProjectCard(name);
  if (card === undefined) return undefined;
  if (![CardType.AUTOMATED, CardType.ACTIVE, CardType.EVENT].includes(card.type)) return undefined;
  const [game, player, p2, p3] = testGame(3, {
    venusNextExtension: true, coloniesExtension: true, moonExpansion: true, turmoilExtension: turmoil,
    skipInitialCardSelection: true,
  });
  // Mid-board, away from the global-parameter bonus steps (-24/-20 C heat, 0 C ocean, 8% oxygen
  // temperature, Venus 8%/16% bonuses), so the card's own effect is what changes.
  setTemperature(game, -16);
  setOxygenLevel(game, 3);
  setVenusScaleLevel(game, 20);
  for (const p of [player, p2, p3]) {
    // high enough that no production cut is capped at what the player has
    p.production.override({megacredits: 10, steel: 10, titanium: 10, plants: 10, energy: 10, heat: 10});
    p.stock.override({megacredits: 500, steel: 20, titanium: 20, plants: 20, energy: 20, heat: 20});
  }
  for (let i = 0; i < 4; i++) player.cardsInHand.push(newProjectCard(CardName.ANTS)!);
  const before = snapshot(game, player);
  const choices: Array<string> = [];
  player.playCard(card);
  runAllActions(game);
  for (let guard = 0; guard < 12; guard++) {
    const input = player.popWaitingFor();
    if (input === undefined) break;
    const next = answer(input, choices);
    if (next !== undefined) player.setWaitingFor(next);
    runAllActions(game);
  }
  const after = snapshot(game, player);
  const d = (a: number, b: number) => b - a;
  const out: any = {production: {}, stock: {}, choices};
  for (const r of RES) {
    const dp = d(before.prod[r], after.prod[r]);
    if (dp) out.production[r] = dp;
    const ds = d(before.stock[r], after.stock[r]);
    if (ds) out.stock[r] = ds;
  }
  out.tr = d(before.tr, after.tr);
  out.temperatureSteps = d(before.temperature, after.temperature) / 2;
  out.oxygenSteps = d(before.oxygen, after.oxygen);
  out.oceans = d(before.oceans, after.oceans);
  out.venusSteps = d(before.venus, after.venus) / 2;
  out.moonSteps = {
    habitatRate: d(before.moon.habitat, after.moon.habitat),
    miningRate: d(before.moon.mining, after.moon.mining),
    logisticRate: d(before.moon.logistic, after.moon.logistic),
  };
  out.tiles = {};
  for (const [t, n] of Object.entries(after.tiles)) if (n - (before.tiles[t] ?? 0)) out.tiles[t] = n - (before.tiles[t] ?? 0);
  out.moonTiles = {};
  for (const [t, n] of Object.entries(after.moonTiles)) if (n - (before.moonTiles[t] ?? 0)) out.moonTiles[t] = n - (before.moonTiles[t] ?? 0);
  out.cardsDrawn = d(before.hand, after.hand);
  out.colonies = d(before.colonies, after.colonies);
  out.fleet = d(before.fleet, after.fleet);
  out.resourcesOnCard = card.resourceCount ?? 0;
  return out;
}

const result: Record<string, unknown> = {};
const errors: Record<string, string> = {};
for (const name of Object.values(CardName)) {
  try {
    const r = probe(name as CardName, false);
    if (r !== undefined) result[name] = r;
  } catch (e) {
    try {  // cards that need Turmoil (delegates, parties)
      const r = probe(name as CardName, true);
      if (r !== undefined) result[name] = {...r, turmoil: true};
    } catch (e2) {
      errors[name] = String((e2 as Error)?.message ?? e2).slice(0, 160);
    }
  }
}
// The server logs to stdout, so the result goes to a file
require('fs').writeFileSync(process.argv[2] ?? 'probed_effects.json', JSON.stringify({cards: result, errors}, null, 1));
