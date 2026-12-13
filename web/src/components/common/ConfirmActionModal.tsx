import React from 'react';
import { AlertTriangle, Download } from 'lucide-react';
import { Modal } from './Modal';
import { Button } from './Button';

interface ConfirmActionModalProps {
  isOpen: boolean;
  title: string;
  count: number;
  onClose: () => void;
  onConfirm: () => void;
  loading?: boolean;
}

export const ConfirmActionModal: React.FC<ConfirmActionModalProps> = ({ isOpen, title, count, onClose, onConfirm, loading = false }) => (
  <Modal isOpen={isOpen} onClose={onClose} title={title} subtitle="Review this queue before starting" footer={<>
    <Button variant="ghost" onClick={onClose} disabled={loading}>Cancel</Button>
    <Button variant="primary" onClick={onConfirm} loading={loading}><Download size={15} /> Queue {count.toLocaleString()} tracks</Button>
  </>}>
    <div style={{ display: 'flex', gap: '14px', alignItems: 'flex-start' }}>
      <AlertTriangle size={22} color="var(--color-warning)" style={{ flexShrink: 0 }} />
      <div>
        <p style={{ margin: 0, color: 'var(--text-primary)', fontWeight: 600 }}>{count.toLocaleString()} tracks will be added to the download queue.</p>
        <p style={{ margin: '10px 0 0', color: 'var(--text-secondary)', lineHeight: 1.5, fontSize: '13px' }}>Existing files are skipped. Actual storage depends on the source and quality; a rough planning estimate is about {(count * 5).toLocaleString()} MB at typical MP3 sizes.</p>
      </div>
    </div>
  </Modal>
);
