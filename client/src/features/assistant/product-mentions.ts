import type {ProductCard} from "./contracts";

type MarkdownNode = {
  type: string;
  value?: string;
  url?: string;
  children?: MarkdownNode[];
};
type Linkable = {href: string; pattern: RegExp};

const NOT_LINKED = new Set(["link", "code", "inlineCode", "heading"]);
const escapeRegExp = (value: string) => value.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");

/** Takes a product out of `waiting` once it is linked: linking every mention turned long answers blue. */
function linkFirstMentions(node: MarkdownNode, waiting: Linkable[]) {
  if (!node.children?.length || NOT_LINKED.has(node.type)) return;
  node.children = node.children.flatMap((child) => {
    if (child.type === "text" && child.value) return split(child.value, waiting);
    linkFirstMentions(child, waiting);
    return child;
  });
}

function split(text: string, waiting: Linkable[]): MarkdownNode[] {
  for (const [index, {href, pattern}] of waiting.entries()) {
    const match = pattern.exec(text);
    if (!match) continue;
    waiting.splice(index, 1);
    return [
      ...split(text.slice(0, match.index), waiting),
      {type: "link", url: href, children: [{type: "text", value: match[0]}]},
      ...split(text.slice(match.index + match[0].length), waiting),
    ];
  }
  return text ? [{type: "text", value: text}] : [];
}

/** Links the first mention of each product of the answer to its page. */
export function productMentions(products: ProductCard[]) {
  return () => (tree: MarkdownNode) => {
    const waiting = products
      .filter((product) => product.name.trim() && product.slug)
      // Longest first, so that "RTX 5060 OC" is not linked inside "RTX 5060 OC White".
      .sort((a, b) => b.name.length - a.name.length)
      .map((product) => ({
        href: `/products/${encodeURIComponent(product.slug)}`,
        // Some catalog names hold double spaces, which the answer does not repeat.
        pattern: new RegExp(product.name.trim().split(/\s+/).map(escapeRegExp).join("\\s+"), "i"),
      }));
    if (waiting.length) linkFirstMentions(tree, waiting);
  };
}
