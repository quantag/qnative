// Forms answer with what the test put in player.answers (first is next); with none left, the form is closed.
export class ActionFormData {
  constructor() { this.data = { title: "", body: "", buttons: [] }; }
  title(t) { this.data.title = t; return this; }
  body(b) { this.data.body = b; return this; }
  button(b) { this.data.buttons.push(b); return this; }
  async show(player) {
    player.forms.push(this.data);
    if (player.answers.length === 0) return { canceled: true, cancelationReason: "UserClosed" };
    let a = player.answers.shift();
    if (typeof a === "function") a = a(this.data);
    return { canceled: false, selection: a };
  }
}
