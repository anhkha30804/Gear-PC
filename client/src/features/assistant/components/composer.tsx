"use client";

import {IconArrowUp} from "@tabler/icons-react";
import {useTranslations} from "next-intl";
import {useEffect, useRef, useState, type FormEvent, type KeyboardEvent} from "react";

import {Button} from "@/components/ui/button";
import {MAX_MESSAGE_CHARS} from "../contracts";

/** `onSend` returns false when the message was not taken; it then stays in the box. */
export function Composer({initialText = "", busy, onSend}: {initialText?: string; busy: boolean; onSend: (text: string) => boolean}) {
  const t = useTranslations("assistant");
  const [text, setText] = useState(initialText);
  const box = useRef<HTMLTextAreaElement>(null);

  // Only with a mouse: on a phone, focus would open the keyboard over the suggestions.
  useEffect(() => {
    if (window.matchMedia("(pointer: fine)").matches) box.current?.focus({preventScroll: true});
  }, []);

  const ready = Boolean(text.trim()) && !busy;

  function submit(event?: FormEvent) {
    event?.preventDefault();
    if (ready && onSend(text.trim())) setText("");
  }

  function onKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    // While Vietnamese or another input method composes a word, Enter belongs to it.
    if (event.key !== "Enter" || event.shiftKey || event.nativeEvent.isComposing) return;
    event.preventDefault();
    submit();
  }

  return (
    <form
      onSubmit={submit}
      className="flex items-end gap-2 rounded-2xl border border-foreground/20 bg-background p-1.5 transition-colors focus-within:border-ring focus-within:ring-3 focus-within:ring-ring/20"
    >
      <textarea
        ref={box}
        rows={1}
        value={text}
        maxLength={MAX_MESSAGE_CHARS}
        aria-label={t("messageLabel")}
        placeholder={t("placeholder")}
        onChange={(event) => setText(event.target.value)}
        onKeyDown={onKeyDown}
        // 16px: iOS zooms the page into any smaller field.
        className="field-sizing-content max-h-40 min-h-10 min-w-0 flex-1 resize-none bg-transparent px-2.5 py-2 text-base leading-6 outline-none placeholder:text-muted-foreground"
      />
      <Button type="submit" className="size-10 rounded-xl" aria-label={t("send")} disabled={!ready}>
        <IconArrowUp className="size-5" aria-hidden="true" />
      </Button>
    </form>
  );
}
