import { createContext, useContext, useMemo, useState } from "react";

const ToastContext = createContext({
  pushToast: () => {},
});

function ToastCard({ toast, onDismiss }) {
  return (
    <div className={`toast toast-${toast.variant || "info"}`}>
      <div className="toast-main">
        <p className="toast-title">{toast.title}</p>
        {toast.message ? <p className="toast-message">{toast.message}</p> : null}
      </div>
      <button type="button" className="toast-dismiss" onClick={() => onDismiss(toast.id)} aria-label="Dismiss notification">
        x
      </button>
    </div>
  );
}

export function ToastProvider({ children }) {
  const [toasts, setToasts] = useState([]);

  function dismissToast(id) {
    setToasts((prev) => prev.filter((item) => item.id !== id));
  }

  function pushToast(payload) {
    const id = `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
    const next = {
      id,
      title: payload?.title || "Notice",
      message: payload?.message || "",
      variant: payload?.variant || "info",
      duration: payload?.duration ?? 3500,
    };
    setToasts((prev) => [...prev, next]);
    window.setTimeout(() => dismissToast(id), next.duration);
  }

  const value = useMemo(() => ({ pushToast }), []);

  return (
    <ToastContext.Provider value={value}>
      {children}
      <div className="toast-viewport" role="status" aria-live="polite">
        {toasts.map((toast) => (
          <ToastCard key={toast.id} toast={toast} onDismiss={dismissToast} />
        ))}
      </div>
    </ToastContext.Provider>
  );
}

export function useToast() {
  return useContext(ToastContext);
}
