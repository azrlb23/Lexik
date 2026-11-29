export type UserRole = "FREE" | "PREMIUM" | "ADMIN";

export interface User {
  id: string;
  full_name: string;
  email: string;
  role: UserRole;
  is_active: boolean;
  created_at: string;
  token_balance?: number;
  ai_trial_remaining?: number;
  ai_chat_allowance_remaining?: number;
  email_verified?: boolean;
}

export interface AuthState {
  user: User | null;
  accessToken: string | null;
  isAuthenticated: boolean;
  isLoading: boolean;
}
