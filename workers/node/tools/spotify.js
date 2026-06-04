/**
 * Spotify Integration Tool
 * Control Spotify playback, manage playlists, search tracks
 */

const SpotifyWebApi = require('spotify-web-api-node');

let spotifyApi = null;

/**
 * Initialize Spotify API client
 */
function initializeClient() {
  if (spotifyApi) return spotifyApi;
  
  const clientId = process.env.SPOTIFY_CLIENT_ID;
  const clientSecret = process.env.SPOTIFY_CLIENT_SECRET;
  const redirectUri = process.env.SPOTIFY_REDIRECT_URI || 'http://localhost:8888/callback';
  const accessToken = process.env.SPOTIFY_ACCESS_TOKEN;
  
  if (!clientId || !clientSecret) {
    throw new Error('SPOTIFY_CLIENT_ID and SPOTIFY_CLIENT_SECRET environment variables not set');
  }
  
  spotifyApi = new SpotifyWebApi({
    clientId,
    clientSecret,
    redirectUri,
    accessToken
  });
  
  console.log('[Spotify] Client initialized');
  return spotifyApi;
}

/**
 * Play a track
 * @param {Object} args - { track_uri, device_id }
 */
async function play_track(args) {
  const { track_uri, device_id = null } = args;
  
  if (!track_uri) {
    throw new Error('track_uri is required');
  }
  
  const api = initializeClient();
  
  try {
    // Get available devices if no device_id specified
    let targetDevice = device_id;
    if (!targetDevice) {
      const devices = await api.getMyDevices();
      if (devices.body.devices.length === 0) {
        throw new Error('No active Spotify devices found');
      }
      targetDevice = devices.body.devices[0].id;
    }
    
    // Play the track
    await api.play({
      device_id: targetDevice,
      uris: [track_uri]
    });
    
    return {
      success: true,
      message: `Now playing: ${track_uri}`,
      device_id: targetDevice
    };
    
  } catch (error) {
    throw new Error(`Failed to play track: ${error.message}`);
  }
}

/**
 * Get current playing track
 * @param {Object} args - empty
 */
async function get_current_track(args) {
  const api = initializeClient();
  
  try {
    const response = await api.getMyCurrentPlaybackState();
    
    if (!response.body.item) {
      return {
        success: true,
        is_playing: response.body.is_playing,
        message: 'No track currently playing'
      };
    }
    
    const track = response.body.item;
    return {
      success: true,
      is_playing: response.body.is_playing,
      track_name: track.name,
      artist: track.artists.map(a => a.name).join(', '),
      album: track.album.name,
      duration_ms: track.duration_ms,
      progress_ms: response.body.progress_ms,
      device: response.body.device.name,
      uri: track.uri
    };
    
  } catch (error) {
    throw new Error(`Failed to get current track: ${error.message}`);
  }
}

/**
 * Create playlist
 * @param {Object} args - { name, description, public }
 */
async function create_playlist(args) {
  const { name, description = '', public: isPublic = false } = args;
  
  if (!name) {
    throw new Error('name is required');
  }
  
  const api = initializeClient();
  
  try {
    // Get current user info
    const user = await api.getMe();
    
    // Create playlist
    const response = await api.createPlaylist(user.body.id, {
      name,
      description,
      public: isPublic
    });
    
    return {
      success: true,
      playlist_name: response.body.name,
      playlist_id: response.body.id,
      url: response.body.external_urls.spotify,
      uri: response.body.uri
    };
    
  } catch (error) {
    throw new Error(`Failed to create playlist: ${error.message}`);
  }
}

/**
 * Add tracks to playlist
 * @param {Object} args - { playlist_id, track_uris }
 */
async function add_to_playlist(args) {
  const { playlist_id, track_uris = [] } = args;
  
  if (!playlist_id || track_uris.length === 0) {
    throw new Error('playlist_id and track_uris are required');
  }
  
  const api = initializeClient();
  
  try {
    const response = await api.addTracksToPlaylist(playlist_id, track_uris);
    
    return {
      success: true,
      snapshot_id: response.body.snapshot_id,
      tracks_added: track_uris.length,
      message: `Added ${track_uris.length} tracks to playlist`
    };
    
  } catch (error) {
    throw new Error(`Failed to add tracks to playlist: ${error.message}`);
  }
}

/**
 * Search for track
 * @param {Object} args - { query, limit }
 */
async function search_track(args) {
  const { query, limit = 20 } = args;
  
  if (!query) {
    throw new Error('query is required');
  }
  
  const api = initializeClient();
  
  try {
    const response = await api.searchTracks(query, { limit });
    
    return {
      success: true,
      count: response.body.tracks.items.length,
      tracks: response.body.tracks.items.map(track => ({
        name: track.name,
        artist: track.artists.map(a => a.name).join(', '),
        album: track.album.name,
        duration_ms: track.duration_ms,
        uri: track.uri,
        url: track.external_urls.spotify
      }))
    };
    
  } catch (error) {
    throw new Error(`Failed to search tracks: ${error.message}`);
  }
}

module.exports = {
  play_track,
  get_current_track,
  create_playlist,
  add_to_playlist,
  search_track
};
