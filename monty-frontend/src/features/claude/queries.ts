import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import api from '../../services/http';

export interface ConnectorStatus {
  server_url: string;
  connected_clients: number;
}

export interface LinkCode {
  code: string;
  expires_at: string;
}

const key = ['claude-connector'] as const;

export const useConnectorStatus = () =>
  useQuery({ queryKey: key, queryFn: async () => (await api.get<ConnectorStatus>('/claude')).data });

export const useLinkCode = () =>
  useMutation({ mutationFn: async () => (await api.post<LinkCode>('/claude/link-code')).data });

export function useDisconnectClaude() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async () => { await api.delete('/claude'); },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: key }),
  });
}
