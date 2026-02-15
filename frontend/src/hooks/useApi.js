import { useState, useEffect, useCallback } from 'react';

const API_BASE = '/api';

export function useApi(endpoint, deps = []) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const fetchData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetch(`${API_BASE}${endpoint}`);
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const json = await res.json();
      setData(json);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [endpoint]);

  useEffect(() => {
    fetchData();
  }, [fetchData, ...deps]);

  return { data, loading, error, refetch: fetchData };
}

export function useRankings(params = {}) {
  const query = new URLSearchParams(params).toString();
  const endpoint = `/rankings${query ? '?' + query : ''}`;
  return useApi(endpoint);
}

export function useTeams() {
  return useApi('/teams');
}

export function useTeam(teamId) {
  return useApi(`/teams/${teamId}`, [teamId]);
}

export function useMatchup(team1Id, team2Id) {
  const endpoint = team1Id && team2Id ? `/matchup/${team1Id}/${team2Id}` : null;
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    if (!endpoint) return;
    setLoading(true);
    fetch(`${API_BASE}${endpoint}`)
      .then(res => res.json())
      .then(setData)
      .catch(err => setError(err.message))
      .finally(() => setLoading(false));
  }, [endpoint]);

  return { data, loading, error };
}

export function useDivergence() {
  return useApi('/divergence');
}

export function useFanVsNational() {
  return useApi('/sentiment/fan-vs-national');
}

export function useSentimentTrend(teamId, days = 30) {
  return useApi(`/sentiment/${teamId}/trend?days=${days}`, [teamId, days]);
}

export function useSentimentPosts(teamId) {
  return useApi(`/sentiment/${teamId}/posts`, [teamId]);
}

export function useMediaArticles(teamId) {
  return useApi(`/sentiment/${teamId}/media`, [teamId]);
}

export function useWeeklyChanges() {
  return useApi('/weekly-changes');
}
