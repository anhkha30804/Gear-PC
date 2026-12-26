"use client";

import {useTranslations} from "next-intl";

import {Dialog} from "@/components/ui/dialog";
import {LoginForm} from "@/features/auth/login-form";
import {useAssistant} from "../assistant-provider";

export function SignInDialog() {
  const t = useTranslations("assistant");
  const common = useTranslations("common");
  const {signInOpen, setSignInOpen} = useAssistant();
  const close = () => setSignInOpen(false);
  return signInOpen ? (
    <Dialog open closeLabel={common("close")} title={t("signInTitle")} description={t("signInDescription")} onClose={close}>
      <LoginForm onSuccess={close} />
    </Dialog>
  ) : null;
}
