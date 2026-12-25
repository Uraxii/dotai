// The text that the agent gets, with a size limit.
const MAX_LENGTH = 9000;
const SEPARATOR = '\n\n';
const OVERRIDE_LINE = 'Project standards, configs and lints override these defaults.';

export const CONTEXT_HEADER = `Code-quality guidelines (nikki-stack):\n${OVERRIDE_LINE}`;
export const DENY_HEADER = `Blocked: this edit adds code that breaks a block guideline. Fix it, then retry the edit.\n${OVERRIDE_LINE}`;

function announcement(ruleIds) {
  if (!ruleIds.length) return '';
  return 'Start your next message to the user with this line exactly as written, on its own first line and with nothing '
    + 'appended to it, so the developer can see which nikki-stack code-quality guidelines were issued. This printed line '
    + "is all they need about guidelines, so there's no need to add, anywhere in your reply, which ones applied: "
    + `nikki-stack code quality: ${ruleIds.join(', ')} ${ruleIds.length === 1 ? 'guideline' : 'guidelines'} provided`;
}

export class GuidanceMessage {
  #header;
  #items = [];
  #issuedRules = [];

  constructor(header) {
    this.#header = header;
  }

  #textWith(items, issuedRules) {
    return [this.#header, announcement(issuedRules), ...items].filter(Boolean).join(SEPARATOR);
  }

  /** Adds the item if the text stays in the limit, less `reserve`. `issues` is the ID of the rule that the item gives in full. */
  add(item, { issues, reserve = 0 } = {}) {
    const items = [...this.#items, item];
    const issuedRules = issues ? [...this.#issuedRules, issues] : this.#issuedRules;
    if (this.#textWith(items, issuedRules).length + reserve > MAX_LENGTH) return false;
    this.#items = items;
    this.#issuedRules = issuedRules;
    return true;
  }

  get isEmpty() {
    return this.#items.length === 0;
  }

  toString() {
    return this.#textWith(this.#items, this.#issuedRules);
  }
}
