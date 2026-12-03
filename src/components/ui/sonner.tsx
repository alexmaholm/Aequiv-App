import { Toaster as Sonner } from "sonner";

type ToasterProps = React.ComponentProps<typeof Sonner>;

const Toaster = ({ ...props }: ToasterProps) => {
  return (
    <Sonner
      className="toaster group"
      // The app draws under the status bar and Dynamic Island (viewport-fit=cover), so toasts at
      // the top start below the top safe area. Without one (desktop, most browsers) this is sonner's default.
      offset={{ top: "max(24px, calc(env(safe-area-inset-top) + 8px))" }}
      mobileOffset={{ top: "max(16px, calc(env(safe-area-inset-top) + 8px))" }}
      toastOptions={{
        classNames: {
          toast:
            "group toast group-[.toaster]:bg-background group-[.toaster]:text-foreground group-[.toaster]:border-border group-[.toaster]:shadow-lg",
          description: "group-[.toast]:text-muted-foreground",
          actionButton: "group-[.toast]:bg-primary group-[.toast]:text-primary-foreground",
          cancelButton: "group-[.toast]:bg-muted group-[.toast]:text-muted-foreground",
        },
      }}
      {...props}
    />
  );
};

export { Toaster };
