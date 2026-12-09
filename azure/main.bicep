@description('Azure region for the app and environment.')
param location string = resourceGroup().location

@description('Public container image, preferably pinned to an immutable version or digest.')
param containerImage string

@secure()
@description('Owner password; minimum 14 characters.')
param appPassword string

@secure()
@description('Session signing secret; use at least 32 random characters.')
param appSecret string

@secure()
@description('MCP bearer token; use at least 32 random characters. OAuth is not implemented yet.')
param mcpAccessToken string

@description('Unique, globally available Container Apps environment name.')
param environmentName string

@description('Unique Container App name.')
param appName string

resource environment 'Microsoft.App/managedEnvironments@2024-03-01' = {
  name: environmentName
  location: location
  properties: {
    appLogsConfiguration: {
      destination: 'none'
    }
  }
}

resource app 'Microsoft.App/containerApps@2024-03-01' = {
  name: appName
  location: location
  properties: {
    managedEnvironmentId: environment.id
    configuration: {
      activeRevisionsMode: 'Single'
      secrets: [
        {
          name: 'app-password'
          value: appPassword
        }
        {
          name: 'app-secret'
          value: appSecret
        }
        {
          name: 'mcp-access-token'
          value: mcpAccessToken
        }
      ]
      ingress: {
        external: true
        targetPort: 8080
        transport: 'auto'
        allowInsecure: false
      }
    }
    template: {
      containers: [
        {
          name: 'code-intelligence-studio'
          image: containerImage
          resources: {
            cpu: json('0.5')
            memory: '1Gi'
          }
          env: [
            {
              name: 'PORT'
              value: '8080'
            }
            {
              name: 'COOKIE_SECURE'
              value: '1'
            }
            {
              name: 'CODE_INTELLIGENCE_DATA_DIR'
              value: '/data'
            }
            {
              name: 'CODE_INTELLIGENCE_MEMORY_DB'
              value: '/data/memory.sqlite3'
            }
            {
              name: 'APP_PASSWORD'
              secretRef: 'app-password'
            }
            {
              name: 'APP_SECRET'
              secretRef: 'app-secret'
            }
            {
              name: 'MCP_ACCESS_TOKEN'
              secretRef: 'mcp-access-token'
            }
          ]
        }
      ]
      scale: {
        minReplicas: 0
        maxReplicas: 1
      }
    }
  }
}

output appUrl string = 'https://${app.properties.configuration.ingress.fqdn}'
