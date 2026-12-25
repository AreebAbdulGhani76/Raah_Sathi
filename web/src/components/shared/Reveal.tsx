"use client";

import { MotionConfig, motion } from "motion/react";
import type { ReactNode } from "react";

/** Fade content in gently. People who ask for less motion get none. */
export function Reveal({
  children,
  order = 0,
  className,
}: {
  children: ReactNode;
  order?: number;
  className?: string;
}) {
  return (
    <MotionConfig reducedMotion="user">
      <motion.div
        className={className}
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.3, delay: Math.min(order, 6) * 0.05, ease: "easeOut" }}
      >
        {children}
      </motion.div>
    </MotionConfig>
  );
}
