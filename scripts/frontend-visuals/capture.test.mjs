import assert from 'node:assert/strict'
import { EventEmitter } from 'node:events'
import http from 'node:http'
import { once } from 'node:events'
import { test } from 'node:test'
import { runInNewContext } from 'node:vm'
import { canonicalPlanHash, catalogHash, datasetHash, validatePlan, unavailableReason, settingsSourceHasSection, scenarioById, sha256 } from './capture-catalog.mjs'
import { createFixture, FIXED_TIME, servicePolicyExampleSnapshot, fulfillCaptureStartupReadiness, nativeSignInExampleMetadata } from './fixture.mjs'
import { utilityScenarios } from './utility-scenarios.mjs'
import { resolveScenes } from './showcase-plan.mjs'
import showcase from './showcase-scenes.json' with { type: 'json' }

const identity = version => ({ repository: 'https://github.com/example/project', ref: 'dev', version, commit: 'a'.repeat(40) })
const planFor = changes => {
  const plan = { schema_version: 1, channel: 'dev', frontend: identity('1.92.0'), backend: identity('2.24.0'),
    scenarios: ['dashboard'], required_scenarios: ['dashboard'], themes: ['dark', 'light'], capabilities: {},
    catalog_sha256: catalogHash, dataset_sha256: datasetHash, tooling_sha256: 'b'.repeat(64), capability_source_sha256: 'c'.repeat(64), ...changes }
  plan.plan_sha256 = canonicalPlanHash(plan)
  return plan
}
class NoWebSockets extends EventEmitter {
  clients = new Set()
  close(callback) { callback() }
}
const open = async (t, extra = {}) => {
  const fixture = await createFixture({ WebSocketServer: NoWebSockets, plan: planFor(), ...extra })
  t.after(() => fixture.close())
  return fixture
}
const post = (fixture, pathname, body) => fetch(fixture.origin + pathname, {
  method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body),
})

test('service policy capture is source and exact protocol gated with literal section coverage', () => {
  const scenario = scenarioById.get('settings-service-policies')
  assert.deepEqual(scenario.kinds, ['image', 'video'])
  assert.equal(scenario.route, '/settings#service-policies')
  assert.equal(scenario.settings_section, 'service-policies')
  assert.deepEqual(scenario.required_capabilities, ['service_policies'])
  assert.deepEqual(scenario.required_protocols, { service_policies_protocol: 1 })
  assert.ok(scenario.required_frontend_files.includes('components/ServicePoliciesPanel.vue'))
  assert.ok(scenario.required_frontend_files.includes('helper/servicePolicies.js'))
  assert.ok(scenario.required_frontend_files.includes('services/servicePolicies.js'))
  for (const source of [`<SettingsSection section-id="service-policies" />`, `<SettingsSection section-id='service-policies' />`]) {
    assert.equal(settingsSourceHasSection(source, 'service-policies'), true)
  }
  assert.equal(settingsSourceHasSection('<SettingsSection section-id="advanced" />', 'service-policies'), false)
  assert.equal(settingsSourceHasSection('<SettingsSection :section-id="service-policies" />', 'service-policies'), false)
  assert.equal(unavailableReason(scenario, planFor({ capabilities: { service_policies: true, service_policies_protocol: 1 } })), null)
  for (const capabilities of [{}, { service_policies: false, service_policies_protocol: 1 }, { service_policies: true },
    { service_policies: true, service_policies_protocol: true }, { service_policies: true, service_policies_protocol: '1' },
    { service_policies: true, service_policies_protocol: 2 }]) {
    assert.ok(unavailableReason(scenario, planFor({ capabilities })))
  }
})

test('policy snapshot contains all forty public service projections without arbitrary configuration', () => {
  const snapshot = servicePolicyExampleSnapshot(planFor({ private_configuration: 'DO-NOT-RETURN-THIS' }))
  assert.equal(snapshot.protocol, 1)
  assert.match(snapshot.context_id, /^[a-f0-9]{64}$/)
  assert.equal(snapshot.services.length, 40)
  assert.equal(new Set(snapshot.services.map(row => row.process_name)).size, 40)
  assert.equal(snapshot.services.filter(row => row.support.auto_update).length, 34)
  assert.equal(snapshot.services.filter(row => row.instance_name !== null).length, 10)
  assert.equal(snapshot.services.find(row => row.config_key === 'dumb_api_service').support.auto_restart, false)
  assert.equal(snapshot.services.find(row => row.config_key === 'sonarr').instance_name, 'Default')
  assert.ok(snapshot.services.some(row => row.enabled) && snapshot.services.some(row => !row.enabled))
  assert.equal(snapshot.defaults.values.enabled, false)
  for (const row of snapshot.services) {
    assert.match(row.revision, /^[a-f0-9]{64}$/)
    assert.deepEqual(Object.keys(row).sort(), ['config_key', 'constraints', 'enabled', 'instance_name', 'label', 'policies', 'process_name', 'revision', 'support'])
    assert.ok(!Object.hasOwn(row, 'config') && !Object.hasOwn(row, 'env') && !Object.hasOwn(row, 'command'))
    assert.equal(row.policies.auto_restart.effective.enabled, false)
  }
  assert.ok(!JSON.stringify(snapshot).includes('DO-NOT-RETURN-THIS'))
  snapshot.services[0].label = 'mutated caller copy'
  assert.equal(servicePolicyExampleSnapshot(planFor()).services[0].label, 'DUMB API')
})

test('policy fixture is read-only through both proxy aliases and requires source protocol support', async t => {
  const supported = { service_policies: true, service_policies_protocol: 1 }
  const fixture = await open(t, { plan: planFor({ capabilities: supported }) })
  for (const path of ['/api/config/service-policies', '/config/service-policies']) {
    const response = await fetch(fixture.origin + path)
    assert.equal(response.status, 200)
    assert.equal(response.headers.get('cache-control'), 'no-store')
    assert.equal((await response.json()).services.length, 40)
    for (const method of ['PATCH', 'POST', 'PUT', 'DELETE']) {
      const refused = await fetch(fixture.origin + path, { method, headers: { 'content-type': 'application/json' },
        body: JSON.stringify({ process_name: 'Sonarr', persist: true, changes: { auto_update: { enabled: true } } }) })
      assert.equal(refused.status, 405)
      await refused.arrayBuffer()
    }
  }
  assert.deepEqual(fixture.state.exampleOperations, [])
  assert.equal(fixture.state.unexpected.length, 8)
  for (const capabilities of [{}, { service_policies: false, service_policies_protocol: 1 },
    { service_policies: true }, { service_policies: true, service_policies_protocol: 2 },
    { service_policies: true, service_policies_protocol: true }, { service_policies: true, service_policies_protocol: '1' }]) {
    const unsupported = await open(t, { plan: planFor({ capabilities }) })
    for (const path of ['/api/config/service-policies', '/config/service-policies']) {
      const response = await fetch(unsupported.origin + path)
      assert.equal(response.status, 405)
      await response.arrayBuffer()
    }
    assert.deepEqual(unsupported.state.exampleOperations, [])
  }
})

test('the tour follows the same enabled Sonarr instance from dashboard to policies', async t => {
  const capabilities = { service_policies: true, service_policies_protocol: 1 }
  const fixture = await open(t, { plan: planFor({ capabilities }) })
  const inventory = await fetch(fixture.origin + '/api/process/processes').then(response => response.json())
  const policies = await fetch(fixture.origin + '/api/config/service-policies').then(response => response.json())
  const sonarr = inventory.processes.find(row => row.process_name === 'Sonarr')
  const policy = policies.services.find(row => row.process_name === 'Sonarr')
  assert.equal(sonarr.enabled, true)
  assert.equal(policy.enabled, sonarr.enabled)
  assert.equal(policy.policies.auto_update.mode, sonarr.config.auto_update_mode)
  assert.equal(policy.constraints.update_effect, 'reschedule')
})

test('notice preference reads expose empty caller-scoped state through both proxy paths without accepting writes', async t => {
  const fixture = await open(t, { plan: planFor({ capabilities: {
    notice_preferences: true, notice_preferences_protocol: 1,
  } }) })
  const paths = ['/api/preferences/notices', '/preferences/notices']
  for (const profile of ['standard', 'authenticated', ...utilityScenarios.map(row => row.profile)]) {
    fixture.resetScenario(profile)
    for (const pathname of paths) {
      const response = await fetch(fixture.origin + pathname)
      assert.equal(response.status, 200, profile + ': ' + pathname)
      assert.equal(response.headers.get('cache-control'), 'no-store')
      const snapshot = await response.json()
      assert.deepEqual(snapshot, {
        schema_version: 1, installation_id: null, principal_scope: profile === 'authenticated' ? 'account' : 'shared',
        principal_id: '0'.repeat(64), server_time: Date.parse(FIXED_TIME) / 1000, revision: 0, records: [],
      })
    }
  }
  assert.deepEqual(fixture.state.unexpected, [])
  assert.deepEqual(fixture.state.exampleOperations, [])
  for (const pathname of paths) {
    for (const method of ['PATCH', 'POST', 'PUT', 'DELETE']) {
      const response = await fetch(fixture.origin + pathname, { method, headers: { 'content-type': 'application/json' }, body: '{}' })
      assert.equal(response.status, 405, method + ': ' + pathname)
      await response.arrayBuffer()
    }
    const unknown = await fetch(fixture.origin + pathname + '/unknown')
    assert.equal(unknown.status, 405)
    await unknown.arrayBuffer()
  }
  assert.equal(fixture.state.unexpected.length, 10)
  assert.deepEqual(fixture.state.exampleOperations, [])
})

test('notice preference reads require the explicit supported source capability and protocol', async t => {
  for (const capabilities of [{}, { notice_preferences: false, notice_preferences_protocol: 1 },
    { notice_preferences: true }, { notice_preferences: true, notice_preferences_protocol: 2 }]) {
    const fixture = await open(t, { plan: planFor({ capabilities }) })
    for (const pathname of ['/api/preferences/notices', '/preferences/notices']) {
      const response = await fetch(fixture.origin + pathname)
      assert.equal(response.status, 405)
      await response.arrayBuffer()
    }
    assert.equal(fixture.state.unexpected.length, 2)
    assert.deepEqual(fixture.state.exampleOperations, [])
  }
})

test('startup history preferences expose only an empty source-gated caller snapshot and refuse mutations', async t => {
  const fixture = await open(t, { plan: planFor({ capabilities: {
    startup_history_preferences: true, startup_history_preferences_protocol: 1,
    startup_readiness_recheck: true, startup_readiness_recheck_protocol: 1,
  } }) })
  const paths = ['/api/preferences/startup-history', '/preferences/startup-history']
  for (const profile of ['standard', 'authenticated', ...utilityScenarios.map(row => row.profile)]) {
    fixture.resetScenario(profile)
    for (const pathname of paths) {
      const response = await fetch(fixture.origin + pathname)
      assert.equal(response.status, 200, profile + ': ' + pathname)
      assert.equal(response.headers.get('cache-control'), 'no-store')
      assert.deepEqual(await response.json(), {
        schema_version: 1, installation_id: null, principal_scope: profile === 'authenticated' ? 'account' : 'shared',
        principal_id: '0'.repeat(64), server_time: Date.parse(FIXED_TIME) / 1000, revision: 0, records: [],
      })
    }
  }
  assert.deepEqual(fixture.state.unexpected, [])
  for (const pathname of paths) {
    for (const method of ['PATCH', 'POST', 'PUT', 'DELETE']) {
      const response = await fetch(fixture.origin + pathname, { method, headers: { 'content-type': 'application/json' }, body: '{}' })
      assert.equal(response.status, 405, method + ': ' + pathname)
      await response.arrayBuffer()
    }
    const unknown = await fetch(fixture.origin + pathname + '/unknown')
    assert.equal(unknown.status, 405)
    await unknown.arrayBuffer()
  }
  for (const pathname of ['/api/process/startup-status/recheck', '/process/startup-status/recheck']) {
    const response = await post(fixture, pathname, { expected_startup_id: 'a'.repeat(64) })
    assert.equal(response.status, 405, pathname + ': readiness execution remains refused')
    await response.arrayBuffer()
  }
  assert.equal(fixture.state.unexpected.length, 12)
  assert.deepEqual(fixture.state.exampleOperations, [])
})

test('startup history reads require their own explicit source capability and exact protocol', async t => {
  for (const capabilities of [{}, { startup_history_preferences: false, startup_history_preferences_protocol: 1 },
    { startup_history_preferences: true }, { startup_history_preferences: true, startup_history_preferences_protocol: 2 },
    { startup_history_preferences: true, startup_history_preferences_protocol: true },
    { startup_history_preferences: true, startup_history_preferences_protocol: '1' },
    { notice_preferences: true, notice_preferences_protocol: 1 },
    { startup_readiness_recheck: true, startup_readiness_recheck_protocol: 1 }]) {
    const fixture = await open(t, { plan: planFor({ capabilities }) })
    for (const pathname of ['/api/preferences/startup-history', '/preferences/startup-history']) {
      const response = await fetch(fixture.origin + pathname)
      assert.equal(response.status, 405)
      await response.arrayBuffer()
    }
    assert.equal(fixture.state.unexpected.length, 2)
    assert.deepEqual(fixture.state.exampleOperations, [])
  }
})

test('Cleanuparr migration preferences expose empty caller-scoped state through both proxy paths without accepting writes', async t => {
  const fixture = await open(t, { plan: planFor({ capabilities: {
    cleanuparr_transition_preferences: true, cleanuparr_transition_preferences_protocol: 1,
  } }) })
  const paths = ['/api/preferences/cleanuparr-migration', '/preferences/cleanuparr-migration']
  for (const profile of ['standard', 'authenticated', 'startup-recovered', ...utilityScenarios.map(row => row.profile)]) {
    fixture.resetScenario(profile)
    for (const pathname of paths) {
      const response = await fetch(fixture.origin + pathname)
      assert.equal(response.status, 200, profile + ': ' + pathname)
      assert.equal(response.headers.get('cache-control'), 'no-store')
      assert.deepEqual(await response.json(), {
        schema_version: 1, installation_id: null, principal_scope: profile === 'authenticated' ? 'account' : 'shared',
        principal_id: '0'.repeat(64), server_time: Date.parse(FIXED_TIME) / 1000, revision: 0, records: [],
      })
    }
  }
  assert.deepEqual(fixture.state.unexpected, [])
  assert.deepEqual(fixture.state.exampleOperations, [])
  for (const pathname of paths) {
    for (const method of ['PATCH', 'POST', 'PUT', 'DELETE']) {
      const response = await fetch(fixture.origin + pathname, { method, headers: { 'content-type': 'application/json' },
        body: JSON.stringify({ updates: [{ kind: 'cleanuparr_migration', subject: 'a'.repeat(64), action: 'dismiss' }] }) })
      assert.equal(response.status, 405, method + ': ' + pathname)
      await response.arrayBuffer()
    }
    const unknown = await fetch(fixture.origin + pathname + '/unknown')
    assert.equal(unknown.status, 405)
    await unknown.arrayBuffer()
    // A rejected write cannot invent a saved preference or migration result.
    const snapshot = await fetch(fixture.origin + pathname).then(response => response.json())
    assert.equal(snapshot.installation_id, null)
    assert.equal(snapshot.revision, 0)
    assert.deepEqual(snapshot.records, [])
  }
  assert.equal(fixture.state.unexpected.length, 10)
  assert.deepEqual(fixture.state.exampleOperations, [])
})

test('Cleanuparr preference reads require their own explicit source capability and exact protocol', async t => {
  for (const capabilities of [{}, { cleanuparr_transition_preferences: false, cleanuparr_transition_preferences_protocol: 1 },
    { cleanuparr_transition_preferences: 'true', cleanuparr_transition_preferences_protocol: 1 },
    { cleanuparr_transition_preferences: true },
    { cleanuparr_transition_preferences: true, cleanuparr_transition_preferences_protocol: 2 },
    { cleanuparr_transition_preferences: true, cleanuparr_transition_preferences_protocol: true },
    { cleanuparr_transition_preferences: true, cleanuparr_transition_preferences_protocol: '1' },
    { notice_preferences: true, notice_preferences_protocol: 1 },
    { startup_history_preferences: true, startup_history_preferences_protocol: 1 },
    { cleanuparr_transition_options: true, cleanuparr_transition_options_protocol: 2 }]) {
    const fixture = await open(t, { plan: planFor({ capabilities }) })
    for (const pathname of ['/api/preferences/cleanuparr-migration', '/preferences/cleanuparr-migration']) {
      const response = await fetch(fixture.origin + pathname)
      assert.equal(response.status, 405)
      await response.arrayBuffer()
    }
    assert.equal(fixture.state.unexpected.length, 2)
    assert.deepEqual(fixture.state.exampleOperations, [])
  }
  const fixture = await open(t, { plan: planFor({ capabilities: {
    cleanuparr_transition_preferences: true, cleanuparr_transition_preferences_protocol: 1,
  } }) })
  for (const pathname of ['/api/preferences/notices', '/preferences/notices',
    '/api/preferences/startup-history', '/preferences/startup-history']) {
    const response = await fetch(fixture.origin + pathname)
    assert.equal(response.status, 405, 'Migration presentation support does not grant another preference namespace: ' + pathname)
    await response.arrayBuffer()
  }
  assert.equal(fixture.state.unexpected.length, 4)
  assert.deepEqual(fixture.state.exampleOperations, [])
})

test('native sign-in preferences allow only an empty caller snapshot, never mutations or credential reads', async t => {
  const fixture = await open(t, { plan: planFor({ capabilities: {
    cleanuparr_native_signin_preferences: true, cleanuparr_native_signin_preferences_protocol: 1,
    cleanuparr_native_credentials: true,
  } }) })
  const paths = ['/api/preferences/cleanuparr-native-signin', '/preferences/cleanuparr-native-signin']
  for (const profile of ['standard', 'authenticated', 'startup-recovered', ...utilityScenarios.map(row => row.profile)]) {
    fixture.resetScenario(profile)
    for (const pathname of paths) {
      const response = await fetch(fixture.origin + pathname)
      assert.equal(response.status, 200)
      assert.equal(response.headers.get('cache-control'), 'no-store')
      assert.deepEqual(await response.json(), {
        schema_version: 1, installation_id: null, principal_scope: profile === 'authenticated' ? 'account' : 'shared',
        principal_id: '0'.repeat(64), server_time: Date.parse(FIXED_TIME) / 1000, revision: 0, records: [],
      })
    }
  }
  assert.deepEqual(fixture.state.unexpected, [])
  assert.deepEqual(fixture.state.exampleOperations, [])
  assert.ok(!fixture.state.calls.some(call => /credentials/.test(call.path)), 'Preference loading must not fetch credentials')
  const subject = nativeSignInExampleMetadata('cleanuparr', 'Default', {
    cleanuparr_native_signin_preferences: true, cleanuparr_native_signin_preferences_protocol: 1,
  }).native_signin_notice_subject
  for (const pathname of paths) {
    for (const method of ['PATCH', 'POST', 'PUT', 'DELETE']) {
      const response = await fetch(fixture.origin + pathname, { method, headers: { 'content-type': 'application/json' },
        body: JSON.stringify({ updates: [{ kind: 'cleanuparr_native_signin', subject, action: 'dismiss' }] }) })
      assert.equal(response.status, 405)
      await response.arrayBuffer()
    }
    const unknown = await fetch(fixture.origin + pathname + '/unknown')
    assert.equal(unknown.status, 405)
    await unknown.arrayBuffer()
    const unchanged = await fetch(fixture.origin + pathname).then(response => response.json())
    assert.equal(unchanged.installation_id, null)
    assert.equal(unchanged.revision, 0)
    assert.deepEqual(unchanged.records, [])
  }
  for (const pathname of ['/api/process/cleanuparr-native-credentials', '/process/cleanuparr-native-credentials']) {
    const response = await fetch(fixture.origin + pathname + '?instance=Default')
    assert.equal(response.status, 405, 'Never model a credential fetch: ' + pathname)
    await response.arrayBuffer()
  }
  assert.equal(fixture.state.unexpected.length, 12)
  assert.deepEqual(fixture.state.exampleOperations, [])
})

test('native sign-in preference reads and metadata require their own exact source gates', async t => {
  const supported = { cleanuparr_native_signin_preferences: true, cleanuparr_native_signin_preferences_protocol: 1 }
  const others = [
    { notice_preferences: true, notice_preferences_protocol: 1 },
    { startup_history_preferences: true, startup_history_preferences_protocol: 1 },
    { cleanuparr_transition_preferences: true, cleanuparr_transition_preferences_protocol: 1 },
    { cleanuparr_native_credentials: true },
  ]
  for (const capabilities of [{}, ...others, { ...supported, cleanuparr_native_signin_preferences: false },
    { ...supported, cleanuparr_native_signin_preferences: 'true' }, { cleanuparr_native_signin_preferences: true },
    ...[true, '1', 0, 2, null].map(protocol => ({ ...supported, cleanuparr_native_signin_preferences_protocol: protocol }))]) {
    const fixture = await open(t, { plan: planFor({ capabilities }) })
    for (const pathname of ['/api/preferences/cleanuparr-native-signin', '/preferences/cleanuparr-native-signin']) {
      const response = await fetch(fixture.origin + pathname)
      assert.equal(response.status, 405)
      await response.arrayBuffer()
    }
    assert.deepEqual(nativeSignInExampleMetadata('cleanuparr', 'Default', capabilities), {})
  }
  const fixture = await open(t, { plan: planFor({ capabilities: supported }) })
  for (const namespace of ['notices', 'startup-history', 'cleanuparr-migration']) {
    for (const prefix of ['/api', '']) {
      const response = await fetch(fixture.origin + prefix + '/preferences/' + namespace)
      assert.equal(response.status, 405, 'Native sign-in support must not authorize ' + namespace)
      await response.arrayBuffer()
    }
  }
})

test('native sign-in subjects match the backend producer for exact keys and remain top-level only', () => {
  const capabilities = { cleanuparr_native_signin_preferences: true, cleanuparr_native_signin_preferences_protocol: 1 }
  // Vectors executed from the actual local backend function in isolation, not a
  // live controller. Include Python ASCII JSON/DEL and surrogate-pair behavior.
  const vectors = [
    ['Default', 'c8b697e3f8f926879ab7560722a01a4f7dd337eb9c2b61199fc4f485dbd68e8c'],
    ['default', 'd7e54cc864e6be2abfa459223ceda7897e159fc59b704d8279d50bd8ed48bf2b'],
    [' Default ', 'ce56e204b706bdc1411f1dbfed22ee88ab4ec50f8da8313bbd9c0a404d3ac8ec'],
    ['Café', '95a2f0c50a7414494abe5fc987238414a16c86b698f912ace4729296aad24a3d'],
    ['实例', '3a6f81a86390bf742dbcaf2a1e2f9ce1895a29a0606c1a6d4177abbd07f00485'],
    ['🚀', 'c4067967360d3a1cfb0ffd4dcb6743e93c7e20f8fcf08779354c15f3b239661f'],
    ['lane\x7f', '8c30a33ceb4da74cd0266b805ccfa25843fd4d9531aad5e7fcdc27a050ede4af'],
    ['quoted"\\line\n', '530be713a9cb21d0f76e3aa3238b02d856b2b2348dc50a88d681f7907236558d'],
  ]
  for (const [key, expected] of vectors) {
    const config = { native_signin_notice_subject: 'do-not-trust-config', instance_name: 'another-key' }
    const row = { config_key: 'cleanuparr', process_name: 'Display name is not an instance key', config,
      ...nativeSignInExampleMetadata('cleanuparr', key, capabilities) }
    assert.equal(row.native_signin_notice_subject, expected)
    assert.match(row.native_signin_notice_subject, /^[a-f0-9]{64}$/)
    assert.equal(row.instance_name, key)
    assert.deepEqual(config, { native_signin_notice_subject: 'do-not-trust-config', instance_name: 'another-key' })
  }
  for (const key of [null, undefined, '', 42, 'a'.repeat(4097)]) {
    assert.equal(nativeSignInExampleMetadata('cleanuparr', key, capabilities).native_signin_notice_subject, null)
  }
  assert.equal(nativeSignInExampleMetadata('sonarr', 'Default', capabilities).native_signin_notice_subject, null)
  assert.match(nativeSignInExampleMetadata('cleanuparr', '🚀'.repeat(4096), capabilities).native_signin_notice_subject, /^[a-f0-9]{64}$/)
})

test('native subject projection preserves process inventory and config bytes through list/detail/graph reads', async t => {
  const legacy = await open(t)
  const fixture = await open(t, { plan: planFor({ capabilities: {
    cleanuparr_native_signin_preferences: true, cleanuparr_native_signin_preferences_protocol: 1,
  } }) })
  const before = await fetch(legacy.origin + '/api/process/processes').then(response => response.json())
  const after = await fetch(fixture.origin + '/api/process/processes').then(response => response.json())
  assert.equal(after.processes.length, before.processes.length, 'Do not invent a Cleanuparr service/config for this protocol')
  assert.ok(!after.processes.some(row => row.config_key === 'cleanuparr'))
  for (let index = 0; index < before.processes.length; index++) {
    const row = after.processes[index]
    assert.equal(row.instance_name, null)
    assert.equal(row.native_signin_notice_subject, null)
    assert.deepEqual(row.config, before.processes[index].config)
    assert.ok(!Object.hasOwn(row.config, 'native_signin_notice_subject'))
    const { instance_name, native_signin_notice_subject, ...rest } = row
    assert.deepEqual(rest, before.processes[index])
    const detail = await fetch(fixture.origin + '/api/process/?process_name=' + encodeURIComponent(row.process_name)).then(response => response.json())
    assert.deepEqual(detail, row)
  }
  const graph = await fetch(fixture.origin + '/api/process/dependency-graph').then(response => response.json())
  assert.deepEqual(graph.processes, after.processes)
  assert.deepEqual(fixture.state.exampleOperations, [])
  assert.deepEqual(fixture.state.unexpected, [])
  assert.ok(!fixture.state.calls.some(call => /credentials/.test(call.path)))
})

test('source-supported startup status binds fresh current proof to immutable ready or recovered history', async t => {
  const fixture = await open(t, { plan: planFor({ capabilities: {
    startup_readiness_recheck: true, startup_readiness_recheck_protocol: 1,
    startup_history_preferences: true, startup_history_preferences_protocol: 1,
  } }) })
  for (const profile of ['standard', 'startup-recovered']) {
    fixture.resetScenario(profile)
    const before = Date.now() / 1000
    const response = await fetch(fixture.origin + '/api/process/startup-status')
    assert.equal(response.status, 200)
    assert.equal(response.headers.get('cache-control'), 'no-store')
    const snapshot = await response.json(), current = snapshot.current_readiness
    assert.match(snapshot.startup_id, /^[a-f0-9]{64}$/)
    assert.equal(snapshot.phase, profile === 'startup-recovered' ? 'degraded' : 'ready')
    assert.equal(snapshot.terminal, true)
    assert.deepEqual(snapshot.expected_services, [...new Set(snapshot.expected_services)].sort())
    assert.ok(snapshot.expected_services.length > 0 && !snapshot.expected_services.includes('Tautulli'), 'Disabled example services are not expected ready')
    assert.equal(current.protocol, 1)
    assert.equal(current.startup_id, snapshot.startup_id)
    assert.equal(current.phase, snapshot.phase)
    assert.deepEqual(current.expected_services, snapshot.expected_services)
    assert.equal(current.history_sha256, sha256(JSON.stringify(snapshot.failures)))
    assert.equal(current.state, 'ready')
    assert.equal(current.fresh, true)
    assert.ok(current.checked_at >= before && current.checked_at <= Date.now() / 1000, 'Proof uses request-time freshness, not the fixed capture date')
    assert.deepEqual(Object.keys(current.services).sort(), snapshot.expected_services)
    assert.deepEqual(Object.keys(snapshot.services).sort(), snapshot.expected_services)
    for (const name of snapshot.expected_services) {
      assert.equal(snapshot.services[name].state, 'ready')
      assert.equal(current.services[name].state, 'ready')
      assert.ok(Number.isSafeInteger(current.services[name].pid) && current.services[name].pid > 0)
      assert.ok(current.services[name].process_created_at > 0 && current.services[name].process_created_at < current.checked_at)
    }
    assert.deepEqual(snapshot.recheck, { id: null, state: 'idle', started_at: null, completed_at: null, error: null })
    assert.equal(snapshot.startup_history_dismissible, profile === 'startup-recovered')
    if (profile === 'startup-recovered') {
      assert.deepEqual(Object.keys(snapshot.failures), ['Sonarr'])
      assert.equal(snapshot.startup_history_subject, sha256(JSON.stringify(['startup-history-v1', snapshot.startup_id, 0, 0, current.history_sha256])))
    } else {
      assert.deepEqual(snapshot.failures, {})
      assert.equal(snapshot.startup_history_subject, null)
    }
    await new Promise(resolve => setTimeout(resolve, 20))
    const later = await (await fetch(fixture.origin + '/process/startup-status')).json()
    assert.ok(later.current_readiness.checked_at > current.checked_at)
    assert.equal(later.startup_id, snapshot.startup_id)
    assert.deepEqual(later.failures, snapshot.failures)
    assert.equal(later.startup_history_subject, snapshot.startup_history_subject)
  }
  assert.deepEqual(fixture.state.unexpected, [])
  assert.deepEqual(fixture.state.exampleOperations, [])
})

test('startup status preserves the exact legacy shape without explicit source recheck protocol support', async t => {
  for (const capabilities of [{}, { startup_readiness_recheck: false, startup_readiness_recheck_protocol: 1 },
    { startup_readiness_recheck: true }, { startup_readiness_recheck: true, startup_readiness_recheck_protocol: 2 },
    { startup_readiness_recheck: true, startup_readiness_recheck_protocol: true },
    { startup_readiness_recheck: true, startup_readiness_recheck_protocol: '1' },
    { startup_history_preferences: true, startup_history_preferences_protocol: 1 }]) {
    const fixture = await open(t, { plan: planFor({ capabilities }) })
    fixture.resetScenario('startup-recovered')
    for (const pathname of ['/api/process/startup-status', '/process/startup-status']) {
      const response = await fetch(fixture.origin + pathname)
      assert.equal(response.status, 200)
      const snapshot = await response.json()
      assert.deepEqual(Object.keys(snapshot), ['phase', 'terminal', 'expected_services', 'services'])
      assert.equal(snapshot.phase, 'ready')
      assert.equal(snapshot.terminal, true)
      assert.ok(snapshot.expected_services.includes('Tautulli'))
      assert.deepEqual(snapshot.services, {})
    }
  }
  for (const capabilities of [{}, { startup_history_preferences: false, startup_history_preferences_protocol: 1 },
    { startup_history_preferences: true, startup_history_preferences_protocol: 2 }]) {
    const fixture = await open(t, { plan: planFor({ capabilities: {
      ...capabilities, startup_readiness_recheck: true, startup_readiness_recheck_protocol: 1,
    } }) })
    fixture.resetScenario('startup-recovered')
    const snapshot = await (await fetch(fixture.origin + '/api/process/startup-status')).json()
    assert.equal(snapshot.phase, 'degraded')
    assert.equal(snapshot.startup_history_subject, null)
    assert.equal(snapshot.startup_history_dismissible, false)
    assert.deepEqual(fixture.state.exampleOperations, [])
  }
})

test('capture readiness uses each requesting document clock across long recordings and new documents', async t => {
  const capabilities = { startup_readiness_recheck: true, startup_readiness_recheck_protocol: 1,
    startup_history_preferences: true, startup_history_preferences_protocol: 1 }
  const fixture = await open(t, { plan: planFor({ capabilities }) })
  fixture.resetScenario('startup-recovered')
  for (const elapsed of [0, 125000, 5]) {
    const now = Date.parse(FIXED_TIME) + elapsed
    let original, fulfilled, wallStart
    const route = {
      request: () => ({ method: () => 'GET', url: () => fixture.origin + '/api/process/startup-status',
        frame: () => ({ evaluate: fn => runInNewContext('(' + fn.toString() + ')()', { Date: { now: () => now } }) }) }),
      fetch: async options => {
        assert.deepEqual(options, { maxRedirects: 0, timeout: 15000 })
        wallStart = Date.now() / 1000
        const response = await fetch(fixture.origin + '/api/process/startup-status')
        original = await response.json()
        return { status: () => response.status, json: async () => original,
          headers: () => ({ ...Object.fromEntries(response.headers), 'content-length': '99999', 'content-encoding': 'gzip', 'transfer-encoding': 'chunked' }) }
      },
      fulfill: async options => { fulfilled = options },
    }
    assert.equal(await fulfillCaptureStartupReadiness(route, { origin: fixture.origin, capabilities }), true)
    assert.equal(fulfilled.json.current_readiness.checked_at, now / 1000, 'Proof matches ExampleDate even after 30 seconds or a document-clock reset')
    assert.deepEqual(fulfilled.json, { ...original, current_readiness: { ...original.current_readiness, checked_at: now / 1000 } })
    for (const header of ['content-length', 'content-encoding', 'transfer-encoding']) assert.equal(Object.hasOwn(fulfilled.headers, header), false, 'Rewritten JSON must not inherit stale body framing')
    assert.equal(fulfilled.headers['cache-control'], 'no-store')
    assert.ok(original.current_readiness.checked_at >= wallStart && original.current_readiness.checked_at <= Date.now() / 1000, 'The ordinary API fixture still uses its own wall clock')
    assert.equal(fulfilled.json.startup_history_dismissible, true)
  }
  assert.deepEqual(fixture.state.exampleOperations, [])
  assert.deepEqual(fixture.state.unexpected, [])
})

test('capture clock alignment cannot intercept writes, foreign routes, legacy capabilities or manufacture a fresh proof', async () => {
  const origin = 'http://127.0.0.1:18999'
  const supported = { startup_readiness_recheck: true, startup_readiness_recheck_protocol: 1 }
  for (const options of [
    { capabilities: {} }, { capabilities: { startup_readiness_recheck: false, startup_readiness_recheck_protocol: 1 } },
    { capabilities: { startup_readiness_recheck: true, startup_readiness_recheck_protocol: true } },
    { capabilities: { startup_readiness_recheck: true, startup_readiness_recheck_protocol: '1' } },
    { method: 'POST' }, { pathname: '/api/process/startup-status/recheck' }, { requestOrigin: 'https://example.com' },
  ]) {
    const route = {
      request: () => ({ method: () => options.method || 'GET', url: () => (options.requestOrigin || origin) + (options.pathname || '/api/process/startup-status') }),
      fetch: () => assert.fail('An unrelated or unsupported request must continue unchanged'),
    }
    assert.equal(await fulfillCaptureStartupReadiness(route, { origin, capabilities: options.capabilities || supported }), false)
  }
  for (const snapshot of [{}, { current_readiness: { protocol: 2, fresh: true } }, { current_readiness: { protocol: 1, fresh: false } }]) {
    const response = { status: () => 200, json: async () => snapshot }
    let fulfilled
    const route = {
      request: () => ({ method: () => 'GET', url: () => origin + '/process/startup-status', frame: () => assert.fail('Do not freshen an unsupported or stale proof') }),
      fetch: async () => response, fulfill: async options => { fulfilled = options },
    }
    assert.equal(await fulfillCaptureStartupReadiness(route, { origin, capabilities: supported }), true)
    assert.deepEqual(fulfilled, { response })
  }
  const route = {
    request: () => ({ method: () => 'GET', url: () => origin + '/api/process/startup-status', frame: () => ({ evaluate: async () => NaN }) }),
    fetch: async () => ({ status: () => 200, json: async () => ({ current_readiness: { protocol: 1, fresh: true } }) }),
    fulfill: () => assert.fail('An unavailable document clock must block capture'),
  }
  await assert.rejects(fulfillCaptureStartupReadiness(route, { origin, capabilities: supported }), /capture document clock is unavailable/)
})

test('shared service polls stay read-only and valid across specialist panels', async t => {
  const fixture = await open(t)
  for (const profile of ['standard', ...utilityScenarios.map(row => row.profile)]) {
    fixture.resetScenario(profile)
    for (const pathname of ['/api/process/rclone-optimizer/instances', '/api/process/symlink-backup-manifests', '/api/process/runtime-log-level']) {
      const response = await fetch(fixture.origin + pathname)
      assert.equal(response.status, 200, profile + ': ' + pathname)
      assert.equal(typeof await response.json(), 'object')
    }
  }
  assert.deepEqual(fixture.state.unexpected, [])
  assert.deepEqual(fixture.state.exampleOperations, [])
})

test('individual backup choices expose protocol-1 public identities without claiming eligibility or accepting writes', async t => {
  const fixture = await open(t, { plan: planFor({ capabilities: {
    installation_backup: true, installation_backup_protocol: 1,
    installation_backup_services: true, installation_backup_services_protocol: 1,
  } }) })
  const pathname = '/api/process/installation-backups/services'
  let expected
  for (const profile of ['standard', ...utilityScenarios.map(row => row.profile)]) {
    fixture.resetScenario(profile)
    const response = await fetch(fixture.origin + pathname)
    assert.equal(response.status, 200, profile)
    const choices = await response.json()
    assert.equal(choices.protocol, 1)
    assert.ok(Array.isArray(choices.services) && choices.services.length > 0)
    assert.equal(new Set(choices.services.map(row => row.id)).size, choices.services.length)
    assert.ok(choices.services.some(row => row.id === 'sonarr' && row.name === 'Sonarr'))
    assert.ok(!choices.services.some(row => ['dumb', 'dumb_frontend'].includes(row.id)))
    for (const service of choices.services) {
      assert.equal(typeof service.id, 'string')
      assert.ok(service.id.length > 0 && service.id.length <= 128 && !/[\x00-\x1f\x7f]/.test(service.id))
      assert.ok(typeof service.name === 'string' && service.name.trim())
      assert.equal(service.key, service.id)
      assert.equal(service.instance_name, null)
      assert.equal(typeof service.enabled, 'boolean')
      assert.equal(service.available, false, 'Example data must not claim a service is eligible for backup')
      assert.deepEqual(service.required_service_ids, [])
      assert.ok(service.blocking_reasons.length > 0)
      assert.ok(service.blocking_reasons.every(reason => reason === 'Backup availability has not been checked for this example.'))
      assert.ok(!Object.hasOwn(service, 'service_config'), 'Native configuration is not part of the public list')
    }
    if (expected) assert.deepEqual(choices, expected)
    expected = choices
  }
  assert.deepEqual(fixture.state.unexpected, [])
  assert.deepEqual(fixture.state.exampleOperations, [])
  for (const suffix of ['/services', '/preview', '/start', '/restore/start']) {
    const response = await post(fixture, '/api/process/installation-backups' + suffix, {})
    assert.equal(response.status, 405)
    await response.arrayBuffer()
  }
  const unknown = await fetch(fixture.origin + pathname + '/unknown')
  assert.equal(unknown.status, 405)
  await unknown.arrayBuffer()
  assert.equal(fixture.state.unexpected.length, 5)
  assert.deepEqual(fixture.state.exampleOperations, [])
})

test('shared native database polls report unverified protocol-1 state and refuse conversion operations', async t => {
  const fixture = await open(t, { plan: planFor({ capabilities: {
    api_version: '2.24.0', infinidysk_v2: true, infinidysk_v2_protocol: 1,
    infinidysk_v2_postgres: true, infinidysk_v2_postgres_protocol: 1,
  } }) })
  const base = '/api/process/infinidysk-v2/postgres'
  for (const profile of ['standard', 'onboarding-result', 'setup-connections', ...utilityScenarios.map(row => row.profile)]) {
    fixture.resetScenario(profile)
    // The real shared controller can request this while the major-workflow
    // status is still unknown. No provider or successful conversion is implied.
    const response = await fetch(fixture.origin + base + '/status')
    assert.equal(response.status, 200, profile)
    assert.equal(response.headers.get('cache-control'), 'no-store')
    const status = await response.json()
    assert.equal(status.protocol, 1)
    assert.equal(status.provider, null)
    assert.equal(status.job, null)
    assert.equal(status.ready, false)
    assert.deepEqual(status.actions, { start: false, cutover: false, cancel: false, rollback: false })
    assert.deepEqual(status.blockers, ['The native database state has not been checked for this example.'])
    assert.deepEqual(status.confirmation_texts, {
      cutover: 'SWITCH TO POSTGRESQL', cancel: 'EMPTY MIGRATION TARGET', rollback: 'RESTORE SQLITE SNAPSHOT',
    })
  }
  assert.deepEqual(fixture.state.unexpected, [])
  assert.deepEqual(fixture.state.exampleOperations, [])
  for (const method of ['POST', 'PUT', 'PATCH', 'DELETE']) {
    const response = await fetch(fixture.origin + base + '/status', { method })
    assert.equal(response.status, 405, method)
    await response.arrayBuffer()
  }
  for (const action of ['prepare-target', 'preview', 'start', 'cutover', 'cancel', 'rollback']) {
    const response = await post(fixture, base + '/' + action, {})
    assert.equal(response.status, 405, action)
    await response.arrayBuffer()
  }
  const unknown = await fetch(fixture.origin + base + '/unknown')
  assert.equal(unknown.status, 405)
  await unknown.arrayBuffer()
  assert.equal(fixture.state.unexpected.length, 11)
  assert.deepEqual(fixture.state.exampleOperations, [])
})

test('canonical plan identity ignores key order but detects changed source and configuration', () => {
  const first = planFor({ capabilities: { z: false, a: { second: 2, first: 1 } } })
  const reordered = { ...first, capabilities: { a: { first: 1, second: 2 }, z: false } }
  assert.equal(canonicalPlanHash(first), canonicalPlanHash(reordered))
  assert.equal(validatePlan(reordered), reordered)
  assert.throws(() => validatePlan({ ...first, backend: { ...first.backend, commit: 'd'.repeat(40) } }), /canonical SHA-256/)
})

test('source labels cannot present a development archive as a release', () => {
  assert.throws(() => validatePlan(planFor({ frontend: { ...identity('1.92.0'), tag: 'v1.92.0' } })), /Development source/)
  assert.throws(() => validatePlan(planFor({ channel: 'release' })), /exact version tag/)
  const release = planFor({ channel: 'release', frontend: { ...identity('1.91.0'), ref: 'v1.91.0', tag: 'v1.91.0' },
    backend: { ...identity('2.23.0'), ref: '2.23.0', tag: '2.23.0' } })
  assert.equal(validatePlan(release), release)
})

test('plans reject stale datasets and invalid selections before starting applications', () => {
  assert.throws(() => validatePlan(planFor({ dataset_sha256: '0'.repeat(64) })), /hashes differ/)
  assert.throws(() => validatePlan(planFor({ scenarios: ['imaginary-screen'] })), /Invalid scenario/)
  assert.throws(() => validatePlan(planFor({ themes: ['dark', 'dark'] })), /Plan themes/)
  assert.match(unavailableReason({ id: 'ai-overview', required_capabilities: ['ai_diagnostics'] }, planFor()), /ai_diagnostics/)
})

test('versioned UI requires exact verified protocol support; unknown source gates fail closed', () => {
  const scenario = { id: 'a-future-versioned-panel', required_capabilities: ['example_feature'], required_protocols: { example_protocol: 2 } }
  assert.equal(unavailableReason(scenario, planFor({ capabilities: { example_feature: true, example_protocol: 2 } })), null)
  for (const capabilities of [{ example_feature: true }, { example_feature: true, example_protocol: 1 }]) {
    assert.match(unavailableReason(scenario, planFor({ capabilities })), /example_protocol=2/)
  }
  const unresolved = planFor({ scenarios: ['infinidysk-v2-install'], required_scenarios: ['infinidysk-v2-install'],
    unresolved_capabilities: ['infinidysk_v2_migration_protocol'], capabilities: { infinidysk_v2: true, infinidysk_v2_migration: true } })
  assert.throws(() => validatePlan(unresolved), /could not be resolved from source/)
})

test('fixture rejects operational service writes and malformed requests without recording values', async t => {
  const fixture = await open(t)
  const denied = await post(fixture, '/api/process/start-service', { process_name: 'Sonarr' })
  assert.equal(denied.status, 405)
  await denied.arrayBuffer()
  const malformed = await fetch(fixture.origin + '/api/config/?example=do-not-record-query', { method: 'POST', body: '{example-invalid-private-value' })
  assert.equal(malformed.status, 400)
  await malformed.arrayBuffer()
  assert.deepEqual(fixture.state.unexpected, [
    { method: 'POST', path: '/api/process/start-service' }, { method: 'POST', path: '/api/config/' },
  ])
  assert.doesNotMatch(JSON.stringify(fixture.state), /do-not-record-query|example-invalid-private-value/)
})

test('a completed update check supplies the timestamps consumed by the real frontend', async t => {
  const fixture = await open(t)
  const response = await post(fixture, '/api/process/update-check', { process_name: 'Sonarr' })
  assert.equal(response.status, 200)
  const checked = await response.json()
  assert.equal(checked.status, 'update_available')
  assert.equal(typeof checked.checked_at, 'number')
  assert.equal(checked.next_check_at, null)
  const status = await fetch(fixture.origin + '/api/process/update-status?process_name=Sonarr').then(value => value.json())
  assert.equal(status.update_status.checked_at, checked.checked_at)
  assert.deepEqual(fixture.state.exampleOperations, [])
})

test('retained walkthrough rechecks stay scoped to the known unverified example action', async t => {
  const fixture = await open(t)
  const path = '/api/process/setup/runs/example-run/actions/review-provider'
  const body = { operation: 'recheck', values: {} }
  assert.equal((await post(fixture, path, body)).status, 405)
  fixture.resetScenario('setup-connections')
  const response = await post(fixture, path, body)
  assert.equal(response.status, 200)
  const run = await response.json()
  assert.equal(run.status, 'waiting_input')
  assert.equal(run.actions[0].verification, 'unchecked')
  for (const operation of ['apply', 'confirm', 'retry']) {
    assert.equal((await post(fixture, path, { ...body, operation })).status, 405)
  }
  assert.equal((await post(fixture, path.replace('review-provider', 'unknown-action'), body)).status, 405)
  assert.equal((await post(fixture, path, { operation: 'recheck', values: { api_key: 'not-accepted-example' } })).status, 405)
  assert.equal(fixture.state.exampleOperations.length, 1)
})

test('only harmless UI preferences may be saved in the isolated configuration', async t => {
  const fixture = await open(t)
  const accepted = await post(fixture, '/api/config/', { updates: { dumb: { ui: { sidebar: { show_all_services: true } } } } })
  assert.equal(accepted.status, 200)
  await accepted.arrayBuffer()
  const config = await fetch(fixture.origin + '/api/config/').then(response => response.json())
  assert.equal(config.dumb.ui.sidebar.show_all_services, true)
  const denied = await post(fixture, '/api/config/', { updates: { sonarr: { enabled: false } }, persist: true })
  assert.equal(denied.status, 405)
  await denied.arrayBuffer()
  assert.equal(fixture.state.configRequests[0].accepted, 'example_ui_preferences')
})

test('empty setup lookup uses the exact backend absence contract and creates no run', async t => {
  const fixture = await open(t)
  const response = await fetch(fixture.origin + '/api/process/setup/runs/latest')
  assert.equal(response.status, 404)
  assert.deepEqual(await response.json(), { detail: 'No setup run has been created.' })
  assert.equal(fixture.expectedFailure('/api/process/setup/runs/latest', 404), true)
  assert.deepEqual(fixture.state.exampleOperations, [])
  assert.deepEqual(fixture.state.unexpected, [])
})

test('simulated setup start is restricted to terminal example scenarios and produces no real operation', async t => {
  const fixture = await open(t)
  const payload = { plan_id: 'example-plan', idempotency_key: 'example-idempotency' }
  const denied = await post(fixture, '/api/process/setup/runs', payload)
  assert.equal(denied.status, 405)
  await denied.arrayBuffer()
  fixture.resetScenario('onboarding-result')
  const accepted = await post(fixture, '/api/process/setup/runs', payload)
  assert.equal(accepted.status, 200)
  const run = await accepted.json()
  assert.equal(run.status, 'waiting_input')
  assert.match(run.message, /Simulated documentation setup example/)
  assert.deepEqual(fixture.state.exampleOperations.map(row => row.operation), ['in_memory_simulated_setup_run'])
})

test('legacy terminal simulation accepts only the released empty optional-options shape', async t => {
  const fixture = await open(t)
  fixture.resetScenario('onboarding-result')
  const payload = { core_services: [{ name: 'riven_backend' }], optional_services: [], optional_service_options: {} }
  const accepted = await post(fixture, '/api/process/start-core-service', payload)
  assert.equal(accepted.status, 200)
  await accepted.arrayBuffer()
  assert.equal(fixture.state.exampleOperations[0].operation, 'in_memory_simulated_legacy_setup')
  const denied = await post(fixture, '/api/process/start-core-service', { ...payload, optional_service_options: { unrelated_service: { enabled: true } } })
  assert.equal(denied.status, 405)
  await denied.arrayBuffer()
})

test('Metrics preserves irregular sampled counters and reports only measured task process rows', async t => {
  const points = [4.1, 16.8, 3.7, 9.2].map((cpu, index) => ({ elapsed_ms: index * 500,
    cpu_percent: cpu, memory_percent: 31.2 + index / 10, memory_total: 1024, memory_used: 320 + index,
    processes: [{ name: 'DUMB Frontend', process_name: 'DUMB Frontend', pid: 1001, rss: 120000, cpu_percent: cpu / 2 }],
  }))
  const fixture = await open(t, { metricsTrace: { points, latest: points.at(-1) } })
  const history = await fetch(fixture.origin + '/api/metrics/history_series').then(response => response.json())
  assert.deepEqual(history.items.map(point => point.system.cpu_percent), [4.1, 16.8, 3.7, 9.2])
  assert.equal(history.items.at(-1).dumb_managed[0].name, 'DUMB Frontend')
  assert.equal(history.items.at(-1).dumb_managed.length, 1)
  const snapshot = await fetch(fixture.origin + '/api/metrics').then(response => response.json())
  assert.equal(snapshot.system.cpu_percent, 9.2)
  assert.equal(snapshot.system.mem.percent, 31.5)
})

test('native proxy removes a repeated Sonarr UrlBase and refuses application writes', async t => {
  const upstream = http.createServer((request, response) => {
    response.setHeader('content-type', 'application/json')
    response.end(JSON.stringify({ pathname: request.url, key: request.headers['x-api-key'] }))
  })
  upstream.listen(0, '127.0.0.1')
  await once(upstream, 'listening')
  t.after(() => new Promise(resolve => { upstream.close(resolve); upstream.closeAllConnections() }))
  const fixture = await open(t, { sonarrOrigin: 'http://127.0.0.1:' + upstream.address().port + '/sonarr' })
  const response = await fetch(fixture.origin + '/service/ui/sonarr/sonarr/Content/styles.css', { headers: { 'X-Api-Key': 'not-forwarded-example' } })
  assert.deepEqual(await response.json(), { pathname: '/sonarr/Content/styles.css', key: '0123456789abcdef0123456789abcdef' })
  const denied = await post(fixture, '/service/ui/sonarr/api/v3/series', { title: 'Example Series' })
  assert.equal(denied.status, 405)
  await denied.arrayBuffer()
  assert.deepEqual(fixture.state.unexpected, [{ method: 'POST', path: '/service/ui/sonarr/api/v3/series' }])
})

test('live map and settings captures are gated on the actual frontend surface', () => {
  const expanded = scenarioById.get('dashboard-expanded')
  assert.deepEqual(expanded.required_frontend_files, ['components/StackOverview.vue'])
  assert.deepEqual(expanded.kinds, ['image', 'video'])
  const map = scenarioById.get('live-service-map')
  assert.deepEqual(map.kinds, ['image', 'video'])
  assert.equal(map.route, '/process-map')
  assert.deepEqual(map.required_frontend_files, ['pages/process-map.vue'])
  for (const id of ['dashboard', 'service-artwork']) {
    const row = scenarioById.get('settings-' + id)
    assert.equal(row.route, '/settings#' + id)
    assert.equal(row.settings_section, id)
    assert.equal(row.settings_source, 'pages/settings.vue')
    assert.equal(settingsSourceHasSection('<SettingsSection section-id="' + id + '" />', id), true)
    assert.equal(settingsSourceHasSection('<SettingsSection section-id="about" />', id), false)
  }
})

test('the tour uses real clips in both themes and alternates only for absent features', () => {
  const absent = new Set(['dashboard-expanded', 'live-service-map', 'settings-service-policies'])
  const coverage = [...scenarioById.keys()].flatMap(id => ['dark', 'light'].map(theme =>
    ({ id, theme, status: 'captured', required: true })))
  const development = resolveScenes(showcase.scenes, coverage)
  assert.deepEqual(development.map(row => row.scenario), [
    'dashboard-expanded', 'live-service-map', 'embedded-sonarr', 'service-logs', 'updates', 'settings-service-policies',
  ])
  assert.ok(development.every(row => row.kind === 'video'))
  const older = coverage.map(row => absent.has(row.id)
    ? { ...row, status: 'skipped', required: false, availability: 'unavailable' } : row)
  const release = resolveScenes(showcase.scenes, older)
  assert.deepEqual(release.map(row => row.scenario), [
    'dashboard', 'dependencies', 'embedded-sonarr', 'service-logs', 'updates', 'auto-restart',
  ])
  for (const scenes of [development, release]) {
    assert.equal(scenes.reduce((seconds, row) => seconds + row.duration_seconds, 0), showcase.duration_seconds)
    for (const scene of scenes) assert.ok(scenarioById.get(scene.scenario).kinds.includes(scene.kind))
  }
  for (const invalid of [
    coverage.filter(row => row.id !== 'live-service-map'),
    coverage.map(row => row.id === 'live-service-map' ? { ...row, status: 'blocked' } : row),
    older.map(row => row.id === 'live-service-map' && row.theme === 'dark' ? { ...row, status: 'captured' } : row),
    older.filter(row => row.id !== 'dependencies'),
  ]) assert.throws(() => resolveScenes(showcase.scenes, invalid), /showcase/i)
})

test('Security requires its own route, advertised capability and numeric protocol', () => {
  const scenario = scenarioById.get('security')
  assert.equal(scenario.route, '/dumb-security')
  assert.deepEqual(scenario.required_frontend_files, ['pages/dumb-security.vue'])
  assert.deepEqual(scenario.kinds, ['image'])
  const capabilities = { security_monitoring: true, security_monitoring_protocol: 1 }
  assert.equal(unavailableReason(scenario, planFor({ capabilities })), null)
  for (const unsupported of [{}, { security_monitoring: true }, { security_monitoring_protocol: 1 },
    { ...capabilities, security_monitoring: false }, { ...capabilities, security_monitoring_protocol: '1' },
    { ...capabilities, security_monitoring_protocol: true }, { ...capabilities, security_monitoring_protocol: 2 }]) {
    assert.ok(unavailableReason(scenario, planFor({ capabilities: unsupported })))
  }
})

test('Security examples are authenticated, scenario-scoped and read-only', async t => {
  const capabilities = { security_monitoring: true, security_monitoring_protocol: 1 }
  const fixture = await open(t, { plan: planFor({ capabilities }) })
  const headers = { authorization: 'Bearer example-capture-token' }
  const read = async (path, options = {}) => fetch(fixture.origin + path, { headers, ...options })
  assert.equal((await read('/security/status')).status, 405)
  fixture.resetScenario('security')
  assert.equal((await read('/auth/status')).status, 200)
  assert.deepEqual(await (await read('/security/status')).json(), { version: 1, available: true, enabled: true, reason: '' })
  const overview = await (await read('/security/overview')).json()
  assert.equal(overview.settings.profile, 'standard')
  assert.equal(overview.findings[0].rule, 'administrative-bind')
  assert.equal(overview.findings.length, overview.counts.high)
  assert.equal(overview.inventory.network[0].pid, overview.findings[0].pid)
  assert.equal(overview.lxc_guest_available, undefined)
  assert.equal((await read('/security/overview', { headers: {} })).status, 405)
  assert.equal((await read('/security/overview', { headers: { ...headers, cookie: 'example=1' } })).status, 405)
  assert.equal((await read('/security/overview?unexpected=yes')).status, 405)
  for (const [method, path] of [['POST', 'action'], ['POST', 'history'], ['POST', 'sensor'], ['PUT', 'settings']]) {
    assert.equal((await read('/security/' + path, { method, body: '{}' })).status, 405)
  }
  const unavailable = await open(t)
  unavailable.resetScenario('security')
  assert.equal((await fetch(unavailable.origin + '/security/overview', { headers })).status, 405)
  assert.equal(unavailable.state.unexpected.length, 1)
  assert.equal(fixture.state.unexpected.length, 8)
})
