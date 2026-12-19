"use client";

import { ArrowRight, LoaderCircle } from "lucide-react";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState, type CSSProperties } from "react";

import { DigitsInput, Field } from "@/components/form-bits";
import { PageShell } from "@/components/page-shell";
import { Button } from "@/components/ui/button";
import { useRequireAuth } from "@/lib/auth";
import {
  TRANSACTION_LABEL,
  type WalletData,
  type WalletTransaction,
} from "@/lib/bookings";
import { getErrorMessage } from "@/lib/errors";
import { formatToman, toFa } from "@/lib/format";
import { createAttemptKeys } from "@/lib/idempotency";
import { formatJalaliDateTime } from "@/lib/jalali";

const PRESETS = [500_000, 1_000_000, 2_000_000, 5_000_000];
const MIN_AMOUNT = 10_000;
const MAX_AMOUNT = 100_000_000;

type TopUpResponse = {
  payment_url?: string;
  authority?: string;
  balance?: number;
};

// Staggered entrance delay index (see .stagger in globals.css)
function stagger(index: number): CSSProperties {
  return { "--i": index } as CSSProperties;
}

export default function WalletPage() {
  const router = useRouter();
  const { user, ready, authFetch } = useRequireAuth();

  const [wallet, setWallet] = useState<WalletData | null>(null);
  const [amount, setAmount] = useState("1000000");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const [attempts] = useState(createAttemptKeys);

  const reload = useCallback(async () => {
    setWallet(await authFetch<WalletData>("/wallet/"));
  }, [authFetch]);

  useEffect(() => {
    if (!ready || !user) return;
    let active = true;

    const params = new URLSearchParams(window.location.search);
    const paymentResult = params.get("payment");
    const paidAmount = Number(params.get("amount"));
    const refId = params.get("ref_id");

    authFetch<WalletData>("/wallet/")
      .then((data) => {
        if (!active) return;
        setWallet(data);

        if (paymentResult === "success") {
          const amountText = paidAmount ? formatToman(paidAmount) : "مبلغ";
          const refText = refId ? ` (کد پیگیری: ${toFa(refId)})` : "";
          setSuccess(`${amountText} با موفقیت به کیف پول اضافه شد.${refText}`);
          router.replace("/wallet");
        } else if (paymentResult === "cancelled") {
          setError("پرداخت توسط شما لغو شد.");
          router.replace("/wallet");
        } else if (paymentResult === "failed") {
          setError("پرداخت ناموفق بود. مبلغی از حساب شما کسر نشده است.");
          router.replace("/wallet");
        }
      })
      .catch((err) => {
        if (active) setError(getErrorMessage(err));
      });
    return () => {
      active = false;
    };
  }, [ready, user, authFetch, router]);

  async function handleTopUp() {
    const value = Number(amount);
    if (!value || value < MIN_AMOUNT || value > MAX_AMOUNT) {
      setError("مبلغ باید بین ۱۰ هزار تا ۱۰۰ میلیون تومان باشد.");
      return;
    }

    setLoading(true);
    setError(null);
    setSuccess(null);
    let redirecting = false;
    try {
      const data = await authFetch<TopUpResponse>("/wallet/topup/", {
        method: "POST",
        headers: { "Idempotency-Key": attempts.get(`topup|${value}`) },
        body: JSON.stringify({ amount: value }),
      });
      attempts.reset();

      if (data.payment_url) {
        redirecting = true;
        window.location.href = data.payment_url;
        return;
      }

      await reload();
      setSuccess(`${formatToman(value)} به کیف پول اضافه شد.`);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      if (!redirecting) setLoading(false);
    }
  }

  if (!ready || !user) {
    return <div className="min-h-dvh bg-background" />;
  }

  return (
    <PageShell>
      <header className="flex items-center gap-3 px-6 pb-4 pt-12">
        <button
          type="button"
          onClick={() => router.push("/profile")}
          aria-label="بازگشت"
          className="press flex size-10 items-center justify-center rounded-full bg-card hover:bg-accent"
        >
          <ArrowRight className="size-5" />
        </button>
        <h1 className="text-xl font-bold">کیف پول</h1>
      </header>

      <main className="flex flex-1 flex-col gap-5 px-6 pb-10">
        <section className="animate-scale-in rounded-3xl bg-primary p-6 text-primary-foreground shadow-[0_12px_32px_-12px_rgb(255_199_0/0.55)]">
          <p className="text-sm opacity-70">موجودی</p>
          {wallet ? (
            <p
              key={wallet.balance}
              className="animate-fade-in mt-1 text-3xl font-extrabold"
            >
              {formatToman(wallet.balance)}
            </p>
          ) : (
            <div
              className="mt-2 h-9 w-2/3 animate-pulse rounded-lg bg-black/15"
              aria-hidden="true"
            />
          )}
        </section>

        <section
          className="stagger flex flex-col gap-4 rounded-3xl bg-card p-5"
          style={stagger(1)}
        >
          <h2 className="font-semibold">افزایش موجودی</h2>
          <div className="flex flex-wrap gap-2">
            {PRESETS.map((value) => (
              <button
                key={value}
                type="button"
                aria-pressed={Number(amount) === value}
                onClick={() => setAmount(String(value))}
                className={`press h-10 rounded-full px-4 text-sm font-medium ${
                  Number(amount) === value
                    ? "bg-primary text-primary-foreground"
                    : "bg-secondary hover:bg-accent"
                }`}
              >
                {toFa(new Intl.NumberFormat("en-US").format(value))}
              </button>
            ))}
          </div>

          <Field
            label="مبلغ دلخواه (تومان)"
            htmlFor="amount"
            hint={amount ? formatToman(Number(amount)) : undefined}
          >
            <DigitsInput id="amount" value={amount} onChange={setAmount} />
          </Field>

          {error ? (
            <p
              role="alert"
              className="animate-fade-up px-2 text-sm text-destructive"
            >
              {error}
            </p>
          ) : null}
          {success ? (
            <p
              role="status"
              className="animate-scale-in px-2 text-sm text-green-400"
            >
              {success}
            </p>
          ) : null}

          <Button
            type="button"
            disabled={loading}
            onClick={handleTopUp}
            className="h-14 rounded-full text-base font-bold"
          >
            {loading ? <LoaderCircle className="animate-spin" /> : null}
            {loading ? "در حال انتقال به درگاه…" : "پرداخت و شارژ"}
          </Button>
          <p className="text-center text-xs text-muted-foreground">
            این پرداخت از طریق درگاه آزمایشی (سندباکس زرین‌پال) انجام می‌شود و پول واقعی کم نمی‌شود.
          </p>
        </section>

        <section
          className="stagger flex flex-col gap-3"
          style={stagger(2)}
        >
          <h2 className="px-2 font-semibold">تراکنش‌های اخیر</h2>
          {!wallet && !error ? (
            <ul className="flex flex-col gap-2" aria-hidden="true">
              {[0, 1, 2].map((n) => (
                <li key={n} className="skeleton h-16 rounded-2xl" />
              ))}
            </ul>
          ) : null}
          {wallet && wallet.transactions.length === 0 ? (
            <p className="animate-fade-in px-2 text-sm text-muted-foreground">
              هنوز تراکنشی ثبت نشده است.
            </p>
          ) : null}
          <ul className="flex flex-col gap-2">
            {wallet?.transactions.map((item: WalletTransaction, index) => (
              <li
                key={item.id}
                className="stagger flex items-center justify-between gap-3 rounded-2xl bg-card px-4 py-3"
                style={stagger(Math.min(index, 8))}
              >
                <div className="min-w-0">
                  <p className="text-sm font-medium">
                    {TRANSACTION_LABEL[item.kind]}
                  </p>
                  <p className="mt-0.5 text-xs text-muted-foreground">
                    {formatJalaliDateTime(item.created_at)}
                  </p>
                </div>
                <span
                  className={`shrink-0 text-sm font-bold ${
                    item.amount >= 0 ? "text-green-400" : "text-red-400"
                  }`}
                >
                  <bdi dir="ltr">
                    {item.amount >= 0 ? "+" : "−"}
                    {toFa(
                      new Intl.NumberFormat("en-US").format(Math.abs(item.amount)),
                    )}
                  </bdi>
                </span>
              </li>
            ))}
          </ul>
        </section>
      </main>
    </PageShell>
  );
}
