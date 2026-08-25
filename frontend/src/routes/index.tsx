import React from 'react';
import { Routes, Route, Navigate } from 'react-router-dom';
import AppLayout from '../components/layout/AppLayout';
import LoginPage from '../pages/Login/LoginPage';
import DashboardPage from '../pages/Dashboard/DashboardPage';
import DocumentsPage from '../pages/Documents/DocumentsPage';
import DocumentDetailPage from '../pages/DocumentDetail/DocumentDetailPage';
import ReviewQueuePage from '../pages/ReviewQueue/ReviewQueuePage';
import ReviewDetailPage from '../pages/ReviewDetail/ReviewDetailPage';
import RAGChatPage from '../pages/RAGChat/RAGChatPage';
import SettingsPage from '../pages/Settings/SettingsPage';
import NotFoundPage from '../pages/NotFound/NotFoundPage';

export const AppRoutes: React.FC = () => {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />

      {/* Ana Uygulama Şablonu İçindeki Sayfalar */}
      <Route path="/" element={<AppLayout />}>
        <Route index element={<Navigate to="/dashboard" replace />} />
        <Route path="dashboard" element={<DashboardPage />} />
        <Route path="documents" element={<DocumentsPage />} />
        <Route path="documents/:id" element={<DocumentDetailPage />} />
        <Route path="reviews" element={<ReviewQueuePage />} />
        <Route path="reviews/:id" element={<ReviewDetailPage />} />
        <Route path="rag-chat" element={<RAGChatPage />} />
        <Route path="settings" element={<SettingsPage />} />
        <Route path="*" element={<NotFoundPage />} />
      </Route>
    </Routes>
  );
};

export default AppRoutes;
