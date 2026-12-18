-- OBS Studio Lua Helper: Slideshow Window & Per-App Audio Reconnect
-- Designed for macOS OBS Studio 30.2+ / 33+ with PowerPoint Slide Show capture.
--
-- Why: PowerPoint creates a new macOS window ID each time Slide Show launches.
-- Continuous window polling causes rendering lag; this script reconnects once at
-- load (stopping its timer as soon as matched), automatically on Recording Start,
-- and on demand via Tools -> Scripts -> Reconnect slideshow and app audio.

obs = obslua

local slideshow_source_name = "PowerPoint Slideshow"
local app_filter = "Microsoft PowerPoint"
local title_filter = "PowerPoint Slide Show"
local deck_filter = ""
local audio_sources_csv = "PowerPoint Media,Zoom Student Voices"

function script_description()
  return "Automatically reconnects OBS macOS Screen Capture to the active PowerPoint Slide Show window ID and refreshes isolated per-app audio sources when recording starts (zero continuous polling lag)."
end

function script_defaults(settings)
  obs.obs_data_set_default_string(settings, "slideshow_source", "PowerPoint Slideshow")
  obs.obs_data_set_default_string(settings, "app_filter", "Microsoft PowerPoint")
  obs.obs_data_set_default_string(settings, "title_filter", "PowerPoint Slide Show")
  obs.obs_data_set_default_string(settings, "deck_filter", "")
  obs.obs_data_set_default_string(settings, "audio_sources", "PowerPoint Media,Zoom Student Voices")
end

function script_update(settings)
  slideshow_source_name = obs.obs_data_get_string(settings, "slideshow_source")
  app_filter = obs.obs_data_get_string(settings, "app_filter")
  title_filter = obs.obs_data_get_string(settings, "title_filter")
  deck_filter = obs.obs_data_get_string(settings, "deck_filter")
  audio_sources_csv = obs.obs_data_get_string(settings, "audio_sources")
end

local function trim(s)
  return (s:gsub("^%s*(.-)%s*$", "%1"))
end

function reconnect_slideshow()
  local src = obs.obs_get_source_by_name(slideshow_source_name)
  if src == nil then return end

  local props = obs.obs_source_properties(src)
  local prop = obs.obs_properties_get(props, "window")
  local found = 0

  if prop ~= nil then
    for i = 0, obs.obs_property_list_item_count(prop) - 1 do
      local name = obs.obs_property_list_item_name(prop, i)
      local value = obs.obs_property_list_item_int(prop, i)
      local match_app = (app_filter == "") or (string.find(name, app_filter, 1, true) ~= nil)
      local match_title = (title_filter == "") or (string.find(name, title_filter, 1, true) ~= nil)
      local match_deck = (deck_filter == "") or (string.find(name, deck_filter, 1, true) ~= nil)
      if match_app and match_title and match_deck then
        found = value
        break
      end
    end
  end

  if found ~= 0 then
    obs.timer_remove(reconnect_slideshow)
    local settings = obs.obs_source_get_settings(src)
    if obs.obs_data_get_int(settings, "window") ~= found then
      obs.obs_data_set_int(settings, "window", found)
      obs.obs_data_set_int(settings, "type", 1)
      obs.obs_data_set_bool(settings, "show_hidden_windows", true)
      obs.obs_source_update(src, settings)
      obs.script_log(obs.LOG_INFO, "Slideshow window reconnected: " .. tostring(found))
    end
    obs.obs_data_release(settings)
  end

  obs.obs_properties_destroy(props)
  obs.obs_source_release(src)
end

function reconnect_audio()
  for raw_name in string.gmatch(audio_sources_csv, "([^,]+)") do
    local name = trim(raw_name)
    if name ~= "" then
      local src = obs.obs_get_source_by_name(name)
      if src ~= nil then
        local settings = obs.obs_source_get_settings(src)
        local props = obs.obs_source_properties(src)
        local method = obs.obs_properties_get(props, "type")
        if method ~= nil then
          obs.obs_property_modified(method, settings)
        end
        obs.obs_source_update(src, settings)
        obs.obs_properties_destroy(props)
        obs.obs_data_release(settings)
        obs.obs_source_release(src)
      end
    end
  end
  obs.script_log(obs.LOG_INFO, "Refreshed isolated application audio capture sources.")
end

function on_frontend_event(event)
  if event == obs.OBS_FRONTEND_EVENT_RECORDING_STARTING then
    reconnect_slideshow()
    reconnect_audio()
  end
end

function script_properties()
  local props = obs.obs_properties_create()
  obs.obs_properties_add_text(props, "slideshow_source", "OBS Slideshow Source Name", obs.OBS_TEXT_DEFAULT)
  obs.obs_properties_add_text(props, "app_filter", "App Name Filter", obs.OBS_TEXT_DEFAULT)
  obs.obs_properties_add_text(props, "title_filter", "Window Title Filter", obs.OBS_TEXT_DEFAULT)
  obs.obs_properties_add_text(props, "deck_filter", "Deck Filename Filter (optional)", obs.OBS_TEXT_DEFAULT)
  obs.obs_properties_add_text(props, "audio_sources", "App Audio Sources (comma-separated)", obs.OBS_TEXT_DEFAULT)
  obs.obs_properties_add_button(props, "reconnect_now", "Reconnect slideshow and app audio", function()
    reconnect_slideshow()
    reconnect_audio()
    return true
  end)
  return props
end

function script_load(settings)
  obs.timer_add(reconnect_slideshow, 10000)
  obs.obs_frontend_add_event_callback(on_frontend_event)
  reconnect_audio()
end

function script_unload()
  obs.timer_remove(reconnect_slideshow)
  obs.obs_frontend_remove_event_callback(on_frontend_event)
end
