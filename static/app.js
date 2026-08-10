/* The browser side of the game. It holds no game rules: it draws the
   board, reports clicks to the server, and shows what the server says
   happened. */

const ROWS = 6;
const COLS = 7;
const HUMAN = 1;   // red
const BOT = -1;    // yellow

const state = {
  board: [],       // 6x7 of 1 / -1 / 0, row 0 on top (the server's format)
  over: true,
  waiting: false,  // a request is in flight
};

const statusEl = document.getElementById("status");
const cells = [];      // cells[row][col] -> div
const columns = [];    // column buttons
const bars = [];       // rating bars

/* ---------- build the page ---------- */

const boardEl = document.getElementById("board");
for (let col = 0; col < COLS; col++) {
  const column = document.createElement("button");
  column.className = "column";
  column.setAttribute("aria-label", `Drop in column ${col + 1}`);
  column.addEventListener("click", () => humanMove(col));
  boardEl.appendChild(column);
  columns.push(column);
}
for (let row = 0; row < ROWS; row++) {
  cells.push([]);
  for (let col = 0; col < COLS; col++) {
    const cell = document.createElement("div");
    cell.className = "cell";
    columns[col].appendChild(cell);
    cells[row].push(cell);
  }
}

const ratingsEl = document.getElementById("ratings");
for (let col = 0; col < COLS; col++) {
  const bar = document.createElement("div");
  bar.className = "bar";
  bar.appendChild(Object.assign(document.createElement("div"), { className: "fill" }));
  ratingsEl.appendChild(bar);
  bars.push(bar);
}

document.getElementById("new-game-you").addEventListener("click", () => newGame(true));
document.getElementById("new-game-bot").addEventListener("click", () => newGame(false));

/* ---------- playing ---------- */

function newGame(humanFirst) {
  if (state.waiting) return;  // let the bot's reply land first
  state.board = Array.from({ length: ROWS }, () => Array(COLS).fill(0));
  state.over = false;
  for (const row of cells) for (const cell of row) cell.className = "cell";
  showRatings(null, null);
  refreshColumns();
  if (humanFirst) {
    setStatus("Your move.");
  } else {
    askTheBot(null);
  }
}

function humanMove(col) {
  if (state.over || state.waiting || state.board[0][col] !== 0) return;
  askTheBot(col);
}

async function askTheBot(humanColumn) {
  state.waiting = true;
  setStatus("Bot is thinking…");
  let reply;
  try {
    const response = await fetch("/play", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        board: state.board,
        bot_player: BOT,
        human_column: humanColumn,
      }),
    });
    if (!response.ok) throw new Error(await response.text());
    reply = await response.json();
  } catch {
    state.waiting = false;
    setStatus("No answer from the server — is server.py running?");
    return;
  }

  state.board = reply.board;
  for (const move of reply.moves) {
    if (move.player === BOT && reply.scores) {
      showRatings(reply.scores, move.column);  // the bot rates its options...
      await pause(500);                        // ...then answers
    }
    placeDisc(move);
    await pause(400);
  }

  state.waiting = false;
  if (reply.status === "playing") {
    setStatus("Your move.");
  } else {
    state.over = true;
    if (reply.winning_cells) {
      for (const [row, col] of reply.winning_cells) cells[row][col].classList.add("win");
    }
    setStatus({ human_won: "You win!", bot_won: "Bot wins.", draw: "Draw." }[reply.status]);
  }
  refreshColumns();
}

function refreshColumns() {
  for (const [col, column] of columns.entries()) {
    column.disabled = state.over || state.board[0][col] !== 0;
  }
}

/* ---------- rendering ---------- */

function setStatus(message) {
  statusEl.textContent = message;
}

function placeDisc({ player, row, column }) {
  const cell = cells[row][column];
  cell.classList.add(player === HUMAN ? "red" : "yellow", "drop");
  cell.style.setProperty("--fall", row + 1);
}

function showRatings(scores, pickedColumn) {
  bars.forEach((bar, col) => {
    // scores maps column -> value in [-1, 1]; missing = column was full
    const score = scores ? scores[col] : null;
    const filled = score === null || score === undefined ? 0 : (score + 1) / 2;
    bar.querySelector(".fill").style.height = `${filled * 100}%`;
    bar.classList.toggle("pick", col === pickedColumn);
  });
}

function pause(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

/* ---------- go ---------- */

async function start() {
  try {
    const response = await fetch("/health");
    if (!response.ok) throw new Error();
    newGame(true);
  } catch {
    setStatus("No answer from the server — run: python3 server.py");
  }
}
start();
