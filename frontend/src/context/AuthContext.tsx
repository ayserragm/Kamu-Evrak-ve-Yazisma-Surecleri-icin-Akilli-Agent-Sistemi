import React, { createContext, useContext, useState, useEffect } from 'react';

export interface UserProfile {
  name: string;
  title: string;
  department: string;
  role: 'officer' | 'manager' | 'admin';
  isDemo: boolean;
}

interface AuthContextType {
  user: UserProfile | null;
  isAuthenticated: boolean;
  login: (username: string, password?: string) => Promise<boolean>;
  logout: () => void;
}

const DEFAULT_DEMO_USER: UserProfile = {
  name: 'Uzman Memur (Demo)',
  title: 'Evrak ve Karar İnceleme Uzmanı',
  department: 'Genel Evrak ve Yazışma Dairesi',
  role: 'officer',
  isDemo: true,
};

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<UserProfile | null>(() => {
    const saved = localStorage.getItem('kamu_agent_user');
    if (saved) {
      try {
        return JSON.parse(saved);
      } catch {
        return DEFAULT_DEMO_USER;
      }
    }
    return DEFAULT_DEMO_USER;
  });

  useEffect(() => {
    if (user) {
      localStorage.setItem('kamu_agent_user', JSON.stringify(user));
    } else {
      localStorage.removeItem('kamu_agent_user');
    }
  }, [user]);

  const login = async (username: string): Promise<boolean> => {
    // Development / Demo login
    const newUser: UserProfile = {
      name: username || 'Uzman Memur',
      title: 'Evrak ve Karar İnceleme Uzmanı',
      department: 'Genel Evrak ve Yazışma Dairesi',
      role: 'officer',
      isDemo: true,
    };
    setUser(newUser);
    return true;
  };

  const logout = () => {
    setUser(null);
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        isAuthenticated: !!user,
        login,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};

export default AuthContext;
